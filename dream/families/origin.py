"""§4.3. Rotating beam origins."""
import numpy as np
from dream.families import beams as lm

def grids(cols, period):
    xyz = [lm._blocks(cols[k].astype('f8'), period) for k in 'xyz']
    horizontal = xyz[0] + 1j * xyz[1]
    height = xyz[2]
    valid = np.isfinite(horizontal) & np.isfinite(height) & (abs(horizontal) + abs(height) > 1e-10)
    return (np.where(valid, horizontal, 0), np.where(valid, height, 0), valid)

def angles(horizontal, height, valid, origin, direction, initial, steps):
    """Update each firing's rotation by fitting its projected complex coordinates."""
    rot = initial.copy()
    center = complex(origin[0], origin[1])
    ray = direction[:, 0] + 1j * direction[:, 1]
    for _ in range(steps):
        plane = horizontal * rot.conj()[:, None] - center
        length = plane.real * ray.real + plane.imag * ray.imag + (height - origin[2]) * direction[:, 2]
        reference = center + length * ray
        cross = np.sum(np.where(valid, horizontal * reference.conj(), 0), axis=1)
        rot = np.divide(cross, abs(cross), out=rot, where=abs(cross) > 0)
    return rot

def geometry(cols, basic):
    p = basic['period']
    (h, z, ok) = grids(cols, p)
    if ok.sum(axis=0).min() < 10:
        return None
    rot = np.exp(1j * np.deg2rad(lm._base_angles(np.where(ok, np.rad2deg(np.angle(h)), np.nan).ravel(), np.asarray(basic['azimuth_offsets_deg']))))
    for _ in range(40):
        local = h * rot.conj()[:, None]
        pts = np.stack([local.real, local.imag, z], axis=2)
        means = np.sum(pts * ok[:, :, None], axis=0) / ok.sum(axis=0)[:, None]
        centered = (pts - means) * ok[:, :, None]
        cov = np.einsum('fsd,fse->sde', centered, centered)
        (eigenvalues, eigenvectors) = np.linalg.eigh(cov)
        direction = eigenvectors[:, :, -1].copy()
        direction[np.sum(direction * means, axis=1) < 0] *= -1
        trans = np.eye(3)[None, :, :] - direction[:, :, None] * direction[:, None, :]
        origin = np.linalg.lstsq(trans.reshape(-1, 3), np.einsum('sde,se->sd', trans, means).ravel(), rcond=None)[0]
        if not np.isfinite(origin).all():
            return None
        new = angles(h, z, ok, origin, direction, rot, 2)
        change = np.max(np.abs(new - rot))
        rot = new
        if change < 1e-11:
            break
    plane = h * rot.conj()[:, None] - complex(*origin[:2])
    distance = np.hypot(abs(plane), z - origin[2])[ok]
    quanta = np.array([1, 2, 4, 5, 10, 20]) * 0.001
    errors = [np.quantile(abs(distance - np.rint(distance / q) * q), 0.99) for q in quanta]
    quantum = max((q for (q, e) in zip(quanta, errors) if e <= min(errors) + 2 * np.finfo('f4').eps * distance.max()))
    elevation = np.rad2deg(np.arctan2(direction[:, 2], np.hypot(direction[:, 0], direction[:, 1])))
    offsets = np.rad2deg(np.arctan2(direction[:, 1], direction[:, 0]))
    deg = np.rad2deg(np.angle(rot))
    for tick in (0.01, 0.005, 0.001, 0.0):
        phase = np.median((deg + tick / 2) % tick - tick / 2) if tick else 0.0
        xy = complex(*origin[:2]) * np.exp(1j * np.deg2rad(phase))
        yield dict(basic, azimuth_tick_deg=tick, quantum_m=float(quantum), elevations_deg=elevation.tolist(), azimuth_offsets_deg=(offsets + phase).tolist(), origin=[xy.real, xy.imag, origin[2]])

def distances(cols, model):
    (h, z, ok) = grids(cols, model['period'])
    origin = model['origin']
    el = np.deg2rad(model['elevations_deg'])
    az = np.deg2rad(model['azimuth_offsets_deg'])
    direction = np.column_stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    init = lm._base_angles(np.where(ok, np.rad2deg(np.angle(h)), np.nan).ravel(), np.rad2deg(az))
    rot = angles(h, z, ok, origin, direction, np.exp(1j * np.deg2rad(init)), 5)
    plane = h * rot.conj()[:, None] - complex(*origin[:2])
    r = np.where(ok, np.hypot(abs(plane), z - origin[2]), 0).ravel()[:len(cols)]
    return (r, rot)

def encode_state(cols, model):
    (r, rot) = distances(cols, model)
    if 'range_offset_m' in model:
        r = np.where(r > 0, r - np.resize(model['range_offset_m'], len(r)), 0.0)
    q = np.clip(np.rint(r / model['quantum_m']), 0, 65535).astype('<u2')
    ticks = lm._azimuth_state(np.rad2deg(np.angle(rot)) % 360, model['azimuth_tick_deg'])
    amp = np.nan_to_num(cols['intensity'], posinf=255)
    return dict(range=q, intensity=np.clip(np.rint(amp), 0, 255).astype('u1'), azimuth=ticks, time=np.array(cols['time'][::model['time_stride']], dtype='<f8'))
