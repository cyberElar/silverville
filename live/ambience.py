"""Render the Silverville edit's sound field. Run python -B live/ambience.py."""

import json
import math
from pathlib import Path
import sys
import wave

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp" / "live"
sys.path.insert(0, str(ROOT / "tmp" / "live-py"))
sys.path.insert(1, str(ROOT / "live"))
import numpy as np

RATE = 48000
TAU = math.tau
TEST = [dict(shot=s, seconds=d) for s, d in [(0, 4), (15, 4), (3, 4), (18, 4), (5, 3.5), (10, 5)]]


def tone(frequency):
    return np.sin(np.cumsum(frequency) * (TAU / RATE))


def pan(signal, position):
    """Keep central energy steady over a moving equal-power stereo image."""
    p = np.clip(position, -.92, .92)
    return np.stack([signal * np.sqrt(1 - p), signal * np.sqrt(1 + p)], axis=1)


def band(rng, n, center, octaves):
    # Random-phase resonances, with a soft low cut to leave headroom for the train.
    size = 1 << max(12, (n - 1).bit_length())
    f = np.fft.rfftfreq(size, 1 / RATE)
    weight = np.exp(-.5 * (np.log2(np.maximum(1, f) / center) / octaves) ** 2)
    weight *= np.minimum(f / 50, 1) ** 2 / np.maximum(f / 7200, 1) ** 4
    spec = rng.normal(size=f.size) + 1j * rng.normal(size=f.size)
    wavelet = np.fft.irfft(spec * weight)[:n]
    return wavelet / max(1e-8, np.sqrt(np.mean(wavelet ** 2)))


def drift(rng, n, rate):
    """Smooth independent fluctuations without abrupt level jumps."""
    u = np.arange(n) * rate / RATE
    j = u.astype(np.int32)
    level = rng.uniform(-1, 1, j[-1] + 2)
    mix = .5 - .5 * np.cos(np.pi * (u - j))
    return level[j] * (1 - mix) + level[j + 1] * mix


def scene_levels(shot):
    # Wind, river, tyres, birds, rail and motor gains. The camera height changes
    # what reaches the mix even when the route passes through the same location.
    if shot in (0, 4, 8, 19, 20):
        return (1.07, .19, .32, .34, 0, 0)
    if shot in (1, 5, 12, 13, 18, 23):
        return (.64, .13, .58, .08, 1., .15)
    if shot in (3, 17, 24):
        return (.67, .55, 1., .16, .38, 1.)
    if shot in (10, 16):
        return (.64, .73, .21, .75, 0, 0)
    return (.64, 1., .24, 1., 0, 0)


def stationary(mix, rng, levels):
    n = len(mix)
    wind, water, tyres = levels[:3]
    # The same diffuse beds persist across edits. A shared low band anchors
    # the stereo image. Turbulence and small ripples are more decorrelated.
    for gain, hz, width, weight, spread, rate in (
        (wind, 132, .82, .50, .25, .71),
        (wind, 345, .85, .26, .55, 1.05),
        (wind, 1420, .79, .088, .87, 1.78),
        (water, 425, .66, .43, .53, 1.55),
        (water, 1060, .65, .28, .76, 2.14),
        (water, 2920, .68, .125, .91, 3.27),
        (tyres, 167, .51, .42, .38, .48),
        (tyres, 775, .57, .24, .61, 1.17),
    ):
        shared = band(rng, n, hz, width) * math.sqrt(1 - spread**2)
        slow = (1 + .29 * drift(rng, n, rate)) * gain * weight
        for channel in range(2):
            private = band(rng, n, hz, width) * spread
            mix[:, channel] += (shared + private) * slow * (1 + .26 * drift(rng, n, 4 * rate))


def accents(mix, rng, levels, cuts, shots):
    """Sparse, non-repeating flutter calls with delayed opposite-bank returns."""
    def place(at, sound, position, gain):
        i = round(at * RATE)
        length = min(len(sound), len(mix) - i)
        if length > 0:
            mix[i:i+length] += pan(sound[:length] * gain, position)

    for i, shot in enumerate(shots):
        if scene_levels(shot)[3] < .3:
            continue
        begin, end = cuts[i:i+2] / RATE
        cursor = begin + rng.uniform(.46, 1.09)
        while cursor < end - .48:
            base = rng.uniform(1480, 2160)
            origin = rng.uniform(-.76, .76)
            n_calls = rng.integers(2, 5)
            for j in range(n_calls):
                if cursor > end - .22:
                    break
                sec = rng.uniform(.068, .178)
                n = round(RATE * sec)
                u = np.arange(n) / n
                shape = np.sin(np.pi * u) ** 1.7
                start, bend, finish = rng.uniform([.84, .96, .72], [1.12, 1.32, 1.11])
                contour = (1 - u)**2 * start + 2 * u * (1-u) * bend + u**2 * finish
                freq = base * (contour + .019 * np.sin(u * 21) + .009 * drift(rng, n, 84))
                voice = tone(freq) + .076 * tone(2.01 * freq) + .057 * band(rng, n, base, .32)
                voice *= shape * (1 + .13 * drift(rng, n, 50))
                amp = rng.uniform(.19, .38) * levels[3, round(cursor * RATE)]
                place(cursor, voice, origin, amp)
                for delay, strength in ((.037, .19), (.071, .118), (.129, .064)):
                    place(cursor + delay, voice, -.52 * origin, strength * amp)
                cursor += sec + rng.uniform(.029, .135)
            cursor += rng.uniform(1.85, 4.05)

    # Little groups of ripples, each made of damped bubble resonances.
    at = .22
    while at < len(mix) / RATE - .05:
        at += rng.exponential(.26)
        if at >= len(mix) / RATE:
            break
        gain = levels[1, int(at * RATE)] * rng.uniform(.046, .15)
        pos = rng.uniform(-.83, .83)
        for _ in range(rng.integers(4, 13)):
            life = rng.uniform(.005, .02)
            u = np.arange(int(5 * life * RATE)) / (RATE * life)
            src = tone(rng.uniform(360, 1370) * (1 + .14 * u))
            place(at + rng.uniform(0, .156), src * u * np.exp(1 - u), pos, gain)


def trajectory(motion, camera, kind, seconds, time):
    """Project the nearest passing vehicle into the animated camera's XY basis."""
    key = np.linspace(0, seconds, max(3, round(seconds * 32)))
    car = None
    if motion and camera:
        _, offset, eye, aim, _, end, dest, _ = camera
        eyes, targets = np.linspace(eye, end, len(key)), np.linspace(aim, dest, len(key))
        forward = (targets - eyes)[:, :2]
        right = np.stack([forward[:, 1], -forward[:, 0]], axis=1)
        right /= np.maximum(.001, np.linalg.norm(right, axis=1, keepdims=True))
        best = np.inf
        for actor in motion["actors"]:
            if actor["kind"] != kind or not actor.get("visible", True):
                continue
            # Use the closest interior carriage as the rail sound's anchor.
            if kind == "rail" and actor["asset"] != "railMid":
                continue
            path = np.asarray(motion["paths"][actor["route"]])
            times = key + offset + actor["phase"]
            if actor.get("cycle"):
                times %= actor["cycle"]
            if times[0] < 0 or times[-1] > path[-1, 0] or np.any(np.diff(times) < 0):
                continue
            xyz = np.stack([np.interp(times, path[:, 0], path[:, k]) for k in (1, 2, 3)], axis=1)
            delta = xyz - eyes
            distance = np.linalg.norm(delta, axis=1)
            score = np.mean(distance)
            if score < best:
                best = score
                bearing = np.sum(right * delta[:, :2], axis=1) / np.maximum(1, distance)
                speed = np.linalg.norm(np.gradient(xyz, key, axis=0), axis=1)
                car = distance, bearing, speed
    if car is None:
        u = key / seconds - .5
        car = (30 + 95 * u**2, -.9*u, np.full_like(key, 18 if kind == "rail" else 9))
    return tuple(np.interp(time, key, v) for v in car)


def vehicles(mix, rng, start, end, gain, motion, camera, kind):
    n = len(mix)
    t = (np.arange(n) - start) / RATE
    distance, bearing, speed = trajectory(motion, camera, kind, (end - start)/RATE, t)
    # Compress the distance range and leave a diffuse central component for
    # reflections. Bearing follows the camera pan, including station close-ups.
    level = gain * np.clip((50 / (distance + 9))**.61, .12, 1.45)
    rate = 1 - np.clip(np.gradient(distance) * RATE / 343, -.08, .08)
    if kind == "rail":
        roll = np.cumsum(speed * rate) / RATE
        axle = np.mod(roll, 19.2)
        beat = sum(np.exp(-((axle - p) / .59)**2) for p in (1.72, 4.3, 14.9, 17.48))
        click = .36 * band(rng, n, 419, .49) + .14 * band(rng, n, 1330, .47)
        pressure = .56 * band(rng, n, 104, .68) + .45 * band(rng, n, 245, .55)
        rushing = .39 * band(rng, n, 752, .69) + .17 * band(rng, n, 2130, .63)
        traction = tone((95 + 4.1 * speed + 3 * drift(rng, n, 3.3)) * rate)
        signal = pressure + rushing * (1.07 - .19*np.cos(TAU*roll/19.2)) + beat * click + .12*traction
        level *= np.clip(speed / 19, .12, 1.1)
    else:
        engine = (45 + 2.67 * speed + 1.8 * drift(rng, n, 1.3)) * rate
        signal = .19*tone(engine) + .12*tone(engine*2.002) + .061*tone(engine*3.006)
        signal += .37 * band(rng, n, 117, .44) + .23 * band(rng, n, 684, .71)
    mix += pan(level * signal, .56 * bearing)
    for channel in range(2):
        mix[:, channel] += .16 * level * band(rng, n, 390, .91)


def render(edit, destination):
    shots = [int(row["shot"]) for row in edit]
    durations = np.array([float(row["seconds"]) for row in edit])
    if not shots or not np.all(np.isfinite(durations) & (durations > 0)):
        raise ValueError("Every shot needs a positive duration")
    cuts = np.rint(np.r_[0, durations.cumsum()] * RATE).astype(int)
    if min(np.diff(cuts)) < 2:
        raise ValueError("Shot shorter than two samples")
    n = cuts[-1]
    rng = np.random.default_rng(52703)
    mix = np.zeros((n, 2))
    levels = np.zeros((6, n), dtype=np.float32)
    motion = None
    if (WORK / "movement.json").exists():
        from lenses import SHOTS
        motion = json.loads((WORK / "movement.json").read_text(encoding="utf-8"))
    fades = [0] + [min(round(.53 * RATE), (cuts[i]-cuts[i-1])//3, (cuts[i+1]-cuts[i])//3)
                   for i in range(1, len(shots))] + [0]
    for i, shot in enumerate(shots):
        before, after = fades[i:i+2]
        lo, hi = cuts[i] - before, cuts[i+1] + after
        weight = np.ones(hi-lo)
        if before:
            weight[:2*before] = np.sin(np.linspace(0, np.pi/2, 2*before))**2
        if after:
            weight[-2*after:] = np.cos(np.linspace(0, np.pi/2, 2*after))**2
        profile = np.asarray(scene_levels(shot))
        levels[:, lo:hi] += profile[:, None] * weight
        for kind, intensity in zip(("rail", "bus"), profile[4:]):
            if intensity:
                vehicles(mix[lo:hi], rng, before, hi-lo-after, intensity*np.sqrt(weight),
                         motion, SHOTS[shot] if motion else None, kind)
    stationary(mix, rng, levels)
    accents(mix, rng, levels, cuts, shots)
    for view, sec in ((mix, .88), (mix[::-1], 1.68)):
        count = min(n // 2, round(sec * RATE))
        view[:count] *= np.sin(np.linspace(0, np.pi/2, count))[:, None] ** 2
    mix -= mix.mean(axis=0)
    mix *= min(10**(-26/20) / np.sqrt(np.mean(mix**2)), .64 / np.max(np.abs(mix)))
    # Triangular dither retains the quiet fade out in 16-bit PCM.
    data = np.rint(32767 * mix + rng.random(mix.shape) - rng.random(mix.shape)).astype("<i2")
    with wave.open(str(destination), "wb") as audio:
        audio.setparams((2, 2, RATE, n, "NONE", "not compressed"))
        audio.writeframes(data.tobytes())
    print(destination, f"{n} frames, {n/RATE:g}s, peak {20*np.log10(np.max(np.abs(mix))):.2f} dBFS"
          f", RMS {10*np.log10(np.mean(mix**2)):.2f} dBFS")


if __name__ == "__main__":
    edit_path = WORK / "edit.json"
    if edit_path.exists():
        render(json.loads(edit_path.read_text(encoding="utf-8-sig")), WORK / "ambience.wav")
    else:
        render(TEST, WORK / "ambience-test.wav")
