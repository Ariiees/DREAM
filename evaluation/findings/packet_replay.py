"""§2, Finding 2. Compare two Ouster driver settings against complete recorded cloud wires."""
from array import array
from collections import Counter,defaultdict
from hashlib import sha256
import json,os,struct,subprocess
from pathlib import Path
from time import monotonic
import numpy as np
from dream.message import DTYPE,ros1_layout
from dream.ros1 import PublicSource
from data.fetch import manifest
NAMESPACE="/dream_packet_replay"

def packet_bytes(data):
    n,=struct.unpack_from('<I',data)
    if len(data)!=n+4:raise ValueError('unexpected recorded PacketMsg layout')
    return data[4:]


def packet_payload(source,ref):
    # Some published PacketMsg schemas use a fixed array. Deserialize the declared ROS1 schema.
    from rosbags.typesys import Stores,get_typestore,get_types_from_msg
    if not hasattr(source,'packet_decoders'):source.packet_decoders={}
    key=(ref.shard,ref.channel)
    if key not in source.packet_decoders:
        c=next(c for c in source.handles[ref.shard].connections if c.id==ref.channel)
        store=get_typestore(Stores.ROS1_NOETIC)
        store.register(get_types_from_msg(c.msgdef,c.msgtype))
        source.packet_decoders[key]=(store,c.msgtype)
    store,msgtype=source.packet_decoders[key]
    return bytes(store.deserialize_ros1(source.message(ref).data,msgtype).buf)


def metadata(packets,paths):
    for reader in packets.handles:
        for c in reader.connections:
            if c.topic.rsplit('/',1)[-1]=='metadata' and c.msgtype=='std_msgs/msg/String':
                for _,_,b in reader.messages([c]):
                    payload=packet_bytes(b).decode();json.loads(payload)
                    return payload,dict(source='recorded latched string',topic=c.topic)
    for path in paths:
        p=Path(path)
        if p.suffix.lower()=='.json':
            payload=p.read_text();json.loads(payload)
            return payload,dict(source='publisher companion',file=p.name)
    # Legacy OS1-64 packets contain 16 columns, each with timestamp, measurement ID and frame ID.
    frame_columns=defaultdict(set);times=defaultdict(list)
    for ref in packets.refs:
        b=packet_payload(packets,ref)
        if len(b) not in (12608,12609):raise ValueError(f'no supplied metadata for non-legacy packet length {len(b)}')
        for off in range(0,12608,788):
            col,frame=struct.unpack_from('<HH',b,off+8)
            frame_columns[frame].add(col);times[frame].append(ref.ts)
        if len(frame_columns)>=5:break
    inner=list(frame_columns)[1:-1]
    if not inner:raise ValueError('too few frames to identify sensor mode')
    width=max(max(frame_columns[k]) for k in inner)+1
    if width not in (512,1024,2048):raise ValueError(f'cannot identify legacy width {width}')
    cadence=float(np.median(np.diff([min(times[k]) for k in inner])))
    if cadence<=0:raise ValueError('no frame cadence for default metadata')
    hz=min((10,20),key=lambda h:abs(1e9/cadence-h))
    mode=f'{width}x{hz}'
    if mode!='2048x10':
        raise ValueError(f'The supplied default geometry covers 2048x10. Observed {mode}.')
    payload=Path(__file__).with_name('os1-2048x10.json').read_text()
    return payload,dict(source='Ouster SDK default OS1-64 geometry',mode=mode,observed_period_ns=cadence)


def rosstring(s):
    b=s.encode();return struct.pack('<I',len(b))+b


def ros1_cloud(msg,seq):
    h=msg.header
    header=struct.pack('<III',seq,h.stamp.sec,h.stamp.nanosec)+rosstring(h.frame_id)
    fields=b''.join(rosstring(f.name)+struct.pack('<IBI',f.offset,f.datatype,f.count) for f in msg.fields)
    return (header+struct.pack('<III',msg.height,msg.width,len(msg.fields))+fields+
            struct.pack('<BIII',msg.is_bigendian,msg.point_step,msg.row_step,len(msg.data))+bytes(msg.data)+bytes([msg.is_dense]))


def compare_fields(a,b,counts):
    layouts=[ros1_layout('LiDAR',v) for v in (a,b)]
    sides=[]
    for data,l in zip((a,b),layouts):
        matrix=np.ndarray((l['h'],l['w'],l['step']),dtype='u1',buffer=data,offset=l['off'],strides=(l['row'],l['step'],1))
        sides.append(matrix.reshape(-1,l['step']))
    left,right=layouts
    for name in sorted(left['fields'].keys()|right['fields'].keys()):
        s=counts[name];s['pairs']+=1
        if name not in left['fields'] or name not in right['fields']:
            s['missing_recorded' if name not in left['fields'] else 'missing_output']+=1;continue
        (x,xt),(y,yt)=left['fields'][name],right['fields'][name]
        if xt!=yt:s['different_type']+=1;continue
        n=min(len(v) for v in sides);width=np.dtype(DTYPE[xt]).itemsize
        equal=np.all(sides[0][:n,x:x+width]==sides[1][:n,y:y+width],axis=1)
        s['comparable_points']+=n;s['different_points']+=int(n-equal.sum());s['unpaired_points']+=abs(len(sides[0])-len(sides[1]))


def ros_run(meta,destagger,log,packets=None,clouds=None):
    from ament_index_python.packages import get_package_prefix
    DRIVER=Path(get_package_prefix("ouster_ros"))/"lib/ouster_ros/os_cloud"
    import rclpy
    from rclpy.qos import QoSProfile,DurabilityPolicy,ReliabilityPolicy
    from ouster_sensor_msgs.msg import PacketMsg
    from std_msgs.msg import String
    from sensor_msgs.msg import PointCloud2
    rclpy.init(args=[])
    node=rclpy.create_node('dream_packet_source',namespace=NAMESPACE)
    params=('--ros-args','-r','__ns:='+NAMESPACE,'-p','proc_mask:=PCL','-p','point_type:=original',
            '-p','organized:=true','-p','destagger:='+str(destagger).lower(),'-p','pub_static_tf:=false',
            '-p','use_system_default_qos:=true')
    meta_pub=node.create_publisher(String,'metadata',QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    packet_pub=node.create_publisher(PacketMsg,'lidar_packets',QoSProfile(depth=128,reliability=ReliabilityPolicy.RELIABLE))
    stats=Counter();fields=defaultdict(Counter);expected=Counter();observed=Counter()
    def callback(msg):
        i=stats['regenerated'];stats['regenerated']+=1
        wire=ros1_cloud(msg,i);hh=sha256(wire).hexdigest();observed[hh]+=1
        if clouds is None or i>=len(clouds.refs):return
        raw=clouds.message(clouds.refs[i]).data;stats['paired_by_ordinal']+=1
        stats['matching_header_stamp']+=int(raw[4:12]==wire[4:12])
        stats['matching_except_ros1_sequence']+=int(raw[4:]==wire[4:])
        compare_fields(raw,wire,fields)
    node.create_subscription(PointCloud2,'points',callback,QoSProfile(depth=32,reliability=ReliabilityPolicy.RELIABLE))
    with log.open('w') as out:
        proc=subprocess.Popen([str(DRIVER),*params],stdout=out,stderr=subprocess.STDOUT)
        try:
            def spin(seconds):
                if proc.poll() is not None:raise RuntimeError(f'os_cloud exited {proc.returncode}, see {log}')
                rclpy.spin_once(node,timeout_sec=max(0.,seconds))
            end=monotonic()+25
            while meta_pub.get_subscription_count()==0 and monotonic()<end:spin(.05)
            meta_pub.publish(String(data=meta))
            while (packet_pub.get_subscription_count()==0 or node.count_publishers(NAMESPACE+'/points')==0) and monotonic()<end:spin(.05)
            if packet_pub.get_subscription_count()==0 or node.count_publishers(NAMESPACE+'/points')==0:
                raise RuntimeError(f'no ready driver graph, see {log}')
            if packets is not None:
                for ref in clouds.refs:expected[sha256(clouds.message(ref).data).hexdigest()]+=1
                begin=monotonic();first=packets.refs[0].ts
                for ref in packets.refs:
                    due=begin+(ref.ts-first)*1e-9
                    while monotonic()<due:spin(min(.025,due-monotonic()))
                    packet_pub.publish(PacketMsg(buf=array('B',packet_payload(packets,ref))))
                    stats['packets_published']+=1;spin(0.)
                end=monotonic()+3
                while monotonic()<end:spin(.02)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=15);node.destroy_node();rclpy.shutdown()
    return dict(stats=stats,per_field=fields,driver=DRIVER.name,parameters=list(params),
                recorded=sum(expected.values()),exact=sum((observed&expected).values()),ros1_sequence='zero-based output ordinal',
                field_pairing='acquisition ordinal; points compared in recorded array order')



def evaluate(folder,out):
    paths=[folder/f for f in manifest()["rellis"]["files"]]
    packets=PublicSource("packets",paths,["/os1_node/lidar_packets"])
    clouds=PublicSource("clouds",paths,["/os1_cloud_node/points"])
    try:
        text,origin=metadata(packets,[])
        digest=sha256(text.encode()).hexdigest()
        values={}
        os.environ.setdefault("ROS_DOMAIN_ID",str(100+os.getpid()%80))
        os.environ["ROS_LOCALHOST_ONLY"]="1"
        os.environ["ROS_LOG_DIR"]=str(out)
        for flag in (False,True):
            key=str(flag).lower()
            values[key]=dict(metadata=origin,metadata_sha256=digest,**ros_run(text,flag,out/("driver-"+key+".log"),packets,clouds))
        return values
    finally:
        packets.close()
        clouds.close()
