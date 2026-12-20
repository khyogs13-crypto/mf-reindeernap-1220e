#!/usr/bin/env python3
"""Snooze Control: a wordless Christmas Eve picture, drawn from scratch.

Santa's reindeer has nodded off in the snow with a sleep mask on, one
harness strap buckled and the other loose, while the loaded sleigh waits
and Santa holds a ringing alarm clock the reindeer is happily ignoring.

Pure standard library: a small supersampling rasteriser (ellipses,
polygons, thick beziers) renders at 2x and box-downsamples to the
1024x1024 PNG the bounty gate asks for. No text anywhere in the picture.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS


class Canvas:
    """RGB canvas addressed in final-image coordinates, stored at SS scale."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                self.px[i] = (r * alpha + self.px[i] * inv) // 255
                self.px[i + 1] = (g * alpha + self.px[i + 1] * inv) // 255
                self.px[i + 2] = (b * alpha + self.px[i + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        """Filled ellipse, optionally rotated (radians)."""
        reach = math.hypot(rx, ry)
        cosr, sinr = math.cos(rot), math.sin(rot)
        y_lo = int((cy - reach) * SS)
        y_hi = int((cy + reach) * SS)
        for yy in range(y_lo, y_hi + 1):
            dy = yy / SS - cy
            # Widest x extent of the rotated ellipse on this row, found by
            # solving the quadratic; cheap enough at this size.
            # (dx*c + dy*s)^2/rx^2 + (-dx*s + dy*c)^2/ry^2 = 1
            a = (cosr / rx) ** 2 + (sinr / ry) ** 2
            b = 2 * dy * (cosr * sinr / rx ** 2 - sinr * cosr / ry ** 2)
            c = (dy * sinr / rx) ** 2 + (dy * cosr / ry) ** 2 - 1
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            root = math.sqrt(disc)
            x0 = (-b - root) / (2 * a) + cx
            x1 = (-b + root) / (2 * a) + cx
            self._span(yy, int(x0 * SS), int(x1 * SS), color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if y0 == y1:
                    continue
                if min(y0, y1) <= yy < max(y0, y1):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def disc(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def thick_line(self, p0, p1, width, color, alpha=255):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(1, int(dist * SS / max(1.0, width * SS * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(p0[0] + (p1[0] - p0[0]) * t,
                      p0[1] + (p1[1] - p0[1]) * t, width / 2, color, alpha)

    def thick_bezier(self, p0, p1, p2, p3, width, color, alpha=255, taper=1.0):
        steps = 90
        prev = None
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
            w = width * (1 - (1 - taper) * t)
            if prev is not None:
                self.thick_line(prev, (x, y), w, color, alpha)
            prev = (x, y)

    def thick_polyline(self, points, width, color, alpha=255):
        for a, b in zip(points, points[1:]):
            self.thick_line(a, b, width, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=255):
        steps = max(8, int(abs(end_deg - start_deg) / 3))
        prev = None
        for i in range(steps + 1):
            ang = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pt = (cx + rx * math.cos(ang), cy + ry * math.sin(ang))
            if prev is not None:
                self.thick_line(prev, pt, width, color, alpha)
            prev = pt

    def ring(self, cx, cy, rx, ry, width, color, alpha=255):
        self.arc(cx, cy, rx, ry, 0, 360, width, color, alpha)

    def rounded_rect(self, x, y, w, h, r, color, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.disc(cx, cy, r, color, alpha)

    def downsample_png(self):
        """Box-downsample SSxSS blocks and encode a PNG (stdlib zlib)."""
        raw = bytearray()
        src = self.px
        stride = W * 3
        for y in range(SIZE):
            raw.append(0)
            top = (y * SS) * stride
            for x in range(SIZE):
                i = top + x * SS * 3
                j = i + stride
                raw.append((src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2)
                raw.append((src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4]) >> 2)
                raw.append((src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5]) >> 2)

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# Palette: deep Christmas-Eve navy, warm lamplight, storybook reds.
NAVY_TOP = (16, 24, 64)
NAVY_LOW = (52, 74, 128)
MOON = (250, 238, 196)
SNOW = (238, 244, 252)
SNOW_SHADE = (196, 214, 240)
PINE = (24, 66, 62)
PINE_DARK = (16, 48, 48)
BROWN = (166, 106, 62)
BROWN_DARK = (122, 74, 42)
CREAM = (244, 222, 190)
ANTLER = (120, 84, 52)
RED = (196, 38, 44)
RED_DARK = (148, 26, 34)
GOLD = (240, 184, 64)
GREEN = (46, 140, 84)
SKIN = (246, 196, 160)
WHITE = (252, 250, 246)
INK = (38, 30, 34)


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_night_sky_and_snow(cv):
    for y in range(0, 760):
        cv.rect(0, y, SIZE, 1, lerp_color(NAVY_TOP, NAVY_LOW, y / 760))
    rng = random.Random(1224)
    for _ in range(170):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, 620)
        r = rng.uniform(1.2, 3.2)
        cv.disc(x, y, r, WHITE, alpha=rng.randint(110, 235))
    # Big warm moon, upper left, with a soft halo.
    for r, a in ((132, 16), (112, 26), (98, 38)):
        cv.disc(150, 148, r, MOON, alpha=a)
    cv.disc(150, 148, 88, MOON)
    cv.disc(118, 122, 15, (236, 218, 168))
    cv.disc(178, 178, 11, (236, 218, 168))
    cv.disc(196, 112, 8, (236, 218, 168))
    # Distant snowy hills.
    cv.ellipse(120, 790, 420, 130, (150, 176, 220))
    cv.ellipse(880, 800, 460, 140, (138, 166, 214))
    # Pine silhouettes framing the scene.
    for x, h, col in ((36, 330, PINE_DARK), (92, 240, PINE),
                      (968, 310, PINE_DARK), (920, 215, PINE)):
        base = 800
        cv.rect(x - 7, base - 46, 14, 52, (84, 56, 38))
        for i in range(4):
            w = 96 - i * 20
            top = base - h + i * (h * 0.20)
            cv.polygon([(x - w / 2, top + h * 0.34), (x + w / 2, top + h * 0.34),
                        (x, top)], col)
        cv.polygon([(x - 16, base - h + 26), (x + 16, base - h + 26),
                    (x, base - h - 4)], SNOW)
    # Snowfield with a soft drift line.
    cv.polygon([(0, 764), (240, 736), (520, 752), (780, 730), (1024, 758),
                (1024, 1024), (0, 1024)], SNOW)
    cv.ellipse(430, 872, 430, 92, SNOW_SHADE, alpha=110)
    cv.ellipse(800, 930, 360, 80, SNOW_SHADE, alpha=90)


def draw_waiting_sleigh(cv):
    """Loaded red sleigh on the right, runners parked in the snow."""
    # Ground shadow.
    cv.ellipse(800, 806, 215, 34, SNOW_SHADE, alpha=170)
    # Gold runners with curled fronts.
    cv.thick_bezier((612, 792), (760, 812), (920, 812), (972, 756),
                    13, GOLD)
    cv.arc(966, 736, 30, 30, -40, 250, 12, GOLD)
    cv.thick_line((700, 788), (716, 706), 11, GOLD)
    cv.thick_line((884, 790), (872, 706), 11, GOLD)
    # Gift sack bulging behind the seat.
    cv.ellipse(884, 520, 104, 122, (122, 62, 52))
    cv.ellipse(852, 470, 66, 58, (140, 76, 60))
    cv.thick_bezier((824, 420), (862, 392), (910, 392), (936, 424), 16,
                    (100, 48, 42))
    # Wrapped presents peeking from the sack (no words, just ribbon crosses).
    for x, y, w, h, col, rib in ((806, 404, 74, 62, GREEN, GOLD),
                                 (884, 384, 64, 56, (70, 110, 200), WHITE),
                                 (850, 452, 56, 48, (150, 80, 180), GOLD)):
        cv.rounded_rect(x, y, w, h, 8, col)
        cv.rect(x + w / 2 - 6, y, 12, h, rib)
        cv.rect(x, y + h / 2 - 6, w, 12, rib)
    # Sleigh body: sweeping red hull with cream trim and gold studs.
    cv.polygon([(626, 596), (700, 660), (830, 684), (946, 656),
                (986, 580), (958, 548), (880, 600), (720, 606),
                (648, 566)], RED)
    cv.thick_bezier((640, 572), (760, 624), (900, 616), (972, 556),
                    17, CREAM)
    cv.thick_bezier((668, 648), (780, 686), (900, 678), (952, 622),
                    10, RED_DARK)
    for x, y in ((716, 634), (790, 650), (862, 646), (922, 622)):
        cv.disc(x, y, 9, GOLD)
    # Warm lamplight spilling from the sleigh front onto the snow.
    cv.ellipse(660, 742, 90, 26, (255, 214, 130), alpha=52)


def draw_santa_with_alarm_clock(cv):
    """Santa standing by the sleigh, holding a ringing alarm clock out
    toward the reindeer, other hand on his hip, one boot tapping."""
    # Boots and legs (one foot raised mid-tap, motion ticks beside it).
    cv.thick_line((756, 640), (748, 742), 34, RED_DARK)
    cv.thick_line((806, 640), (836, 716), 34, RED_DARK)
    cv.ellipse(740, 758, 34, 17, INK)
    cv.ellipse(852, 726, 34, 17, INK, rot=-0.35)
    for dx, dy in ((896, 700), (906, 728), (892, 756)):
        cv.thick_line((dx - 16, dy), (dx + 8, dy - 8), 7, (120, 150, 205))
    # Round belly in a red coat with white trim and black belt.
    cv.ellipse(778, 548, 86, 112, RED)
    cv.rect(768, 452, 20, 196, WHITE)
    cv.rect(700, 576, 158, 34, INK)
    cv.rounded_rect(756, 578, 46, 30, 6, GOLD)
    cv.rounded_rect(766, 586, 26, 14, 4, INK)
    # Left arm on hip (elbow out) — the impatient tell.
    cv.thick_bezier((714, 492), (636, 516), (622, 580), (698, 604),
                    36, RED, taper=0.8)
    cv.disc(700, 604, 20, SKIN)
    # Right arm stretched toward the reindeer, holding the clock.
    cv.thick_bezier((838, 500), (884, 478), (912, 448), (928, 414),
                    34, RED, taper=0.75)
    cv.disc(930, 410, 19, WHITE)  # cuff
    # Head: rosy face, big white beard, red hat with a drooping tip.
    cv.disc(778, 392, 62, SKIN)
    cv.ellipse(778, 452, 66, 58, WHITE)
    cv.ellipse(778, 428, 44, 34, WHITE)
    cv.disc(778, 404, 13, (238, 150, 130))  # nose
    cv.disc(748, 380, 7, INK)               # eyes, glancing left
    cv.disc(796, 380, 7, INK)
    cv.arc(748, 362, 16, 10, 200, 340, 7, WHITE)  # brows
    cv.arc(796, 362, 16, 10, 200, 340, 7, WHITE)
    cv.ellipse(722, 404, 15, 10, (244, 160, 150), alpha=160)
    cv.ellipse(834, 404, 15, 10, (244, 160, 150), alpha=160)
    cv.polygon([(716, 352), (842, 352), (798, 262), (706, 292),
                (724, 340)], RED)
    cv.rounded_rect(710, 338, 140, 30, 15, WHITE)
    cv.disc(700, 296, 20, WHITE)
    # The ringing alarm clock, held high; bells and shake arcs sell it.
    cx, cy = 944, 356
    cv.thick_line((920, 316), (906, 296), 8, GOLD)
    cv.thick_line((968, 316), (982, 296), 8, GOLD)
    cv.ellipse(902, 290, 18, 13, GOLD, rot=-0.6)
    cv.ellipse(986, 290, 18, 13, GOLD, rot=0.6)
    cv.disc(cx, cy, 52, RED)
    cv.disc(cx, cy, 42, WHITE)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cv.disc(cx + 33 * math.cos(a), cy + 33 * math.sin(a), 3.5, INK)
    cv.thick_line((cx, cy), (cx, cy - 28), 7, INK)          # minute hand up
    cv.thick_line((cx, cy), (cx + 20, cy + 12), 7, INK)     # hour hand
    cv.disc(cx, cy, 6, RED)
    cv.thick_line((cx - 30, cy + 44), (cx - 44, cy + 66), 8, GOLD)
    cv.thick_line((cx + 30, cy + 44), (cx + 44, cy + 66), 8, GOLD)
    for r in (70, 92):
        cv.arc(cx, cy, r, r, 150, 215, 8, GOLD)
        cv.arc(cx, cy, r, r, -35, 30, 8, GOLD)


def draw_sleeping_reindeer(cv):
    """The star: sprawled on its side in the snow, sleep mask on, head on
    a gift-box pillow, one harness strap buckled, one loose in the snow."""
    # Soft shadow and a flattened snow nest.
    cv.ellipse(386, 806, 300, 46, SNOW_SHADE, alpha=180)
    cv.ellipse(386, 786, 286, 52, WHITE, alpha=120)
    # Tail poking up at the back.
    cv.ellipse(618, 612, 24, 40, BROWN_DARK, rot=0.55)
    cv.ellipse(630, 594, 13, 22, CREAM, rot=0.55)
    # Far legs tucked under, dark hooves.
    cv.thick_bezier((300, 742), (240, 790), (190, 796), (150, 782),
                    40, BROWN_DARK, taper=0.7)
    cv.ellipse(140, 780, 26, 16, INK, rot=0.3)
    cv.thick_bezier((540, 748), (596, 792), (640, 794), (676, 776),
                    42, BROWN_DARK, taper=0.7)
    cv.ellipse(688, 772, 27, 16, INK, rot=-0.2)
    # Big rounded body lying on its side.
    cv.ellipse(420, 676, 216, 118, BROWN, rot=-0.06)
    cv.ellipse(446, 728, 140, 58, CREAM, rot=-0.06)      # pale belly
    for x, y, r in ((500, 626, 17), (556, 660, 13), (462, 600, 11)):
        cv.disc(x, y, r, (186, 130, 84), alpha=170)       # dappled flank
    cv.ellipse(360, 624, 120, 52, (186, 130, 84), alpha=150, rot=-0.1)
    # Near front leg stretched out in front, hoof flopped.
    cv.thick_bezier((300, 716), (238, 764), (196, 786), (158, 800),
                    44, BROWN, taper=0.68)
    cv.ellipse(146, 802, 30, 17, INK, rot=0.15)
    # Near hind leg kicked out behind.
    cv.thick_bezier((548, 724), (606, 770), (640, 786), (668, 780),
                    46, BROWN, taper=0.68)
    cv.ellipse(682, 778, 29, 16, INK, rot=-0.15)

    # Gift-box pillow under the head.
    cv.rounded_rect(96, 682, 196, 96, 14, GREEN)
    cv.rect(182, 682, 24, 96, GOLD)
    cv.rect(96, 718, 196, 20, GOLD)
    cv.ellipse(168, 672, 26, 14, GOLD, rot=-0.5)
    cv.ellipse(222, 672, 26, 14, GOLD, rot=0.5)

    # Neck sweeping down to the pillow, then the head resting sideways.
    cv.thick_bezier((330, 620), (268, 596), (238, 600), (222, 636),
                    96, BROWN, taper=0.9)
    # Antlers first (behind the head): two branching racks.
    for base, lean, col in (((238, 548), -1, ANTLER), ((292, 540), 1, (140, 100, 64))):
        bx, by = base
        cv.thick_bezier((bx, by), (bx + 26 * lean, by - 84),
                        (bx + 66 * lean, by - 128), (bx + 108 * lean, by - 140),
                        17, col, taper=0.45)
        cv.thick_bezier((bx + 14 * lean, by - 52), (bx + 2 * lean, by - 104),
                        (bx - 12 * lean, by - 132), (bx - 30 * lean, by - 148),
                        12, col, taper=0.4)
        cv.thick_bezier((bx + 44 * lean, by - 104), (bx + 52 * lean, by - 148),
                        (bx + 66 * lean, by - 170), (bx + 88 * lean, by - 182),
                        11, col, taper=0.4)
        cv.thick_bezier((bx + 78 * lean, by - 128), (bx + 104 * lean, by - 156),
                        (bx + 126 * lean, by - 164), (bx + 146 * lean, by - 164),
                        10, col, taper=0.4)
    # A stocking hung on the near antler — somebody decorated the sleeper.
    cv.thick_line((352, 402), (352, 436), 6, GOLD)
    cv.polygon([(332, 436), (374, 436), (374, 492), (398, 512),
                (398, 540), (348, 540), (332, 518)], RED)
    cv.rounded_rect(328, 428, 50, 20, 9, WHITE)
    cv.ellipse(384, 526, 17, 15, WHITE)
    # Ears, one flopped over.
    cv.ellipse(318, 574, 44, 20, BROWN_DARK, rot=0.85)
    cv.ellipse(322, 578, 28, 11, (226, 170, 150), rot=0.85)
    cv.ellipse(196, 556, 42, 19, BROWN, rot=-0.7)
    cv.ellipse(192, 552, 26, 10, (226, 170, 150), rot=-0.7)
    # Head: long muzzle resting on the pillow, cheek squished.
    cv.ellipse(238, 622, 104, 76, BROWN, rot=0.18)
    cv.ellipse(162, 656, 62, 44, CREAM, rot=0.25)          # muzzle
    cv.ellipse(116, 640, 24, 18, (84, 48, 44), rot=0.3)    # nose
    cv.disc(108, 632, 7, (150, 104, 96))                   # nose shine
    cv.arc(150, 678, 26, 14, 15, 150, 6, BROWN_DARK)       # sleepy smile
    cv.ellipse(212, 664, 26, 16, (232, 160, 138), alpha=170)  # cheek blush
    # Sleep mask across the eyes, strap round the head: the gag's core.
    cv.thick_bezier((318, 596), (272, 566), (214, 562), (168, 588),
                    15, (44, 60, 120))
    cv.ellipse(238, 602, 72, 34, (58, 84, 168), rot=0.10)
    cv.ellipse(238, 602, 72, 34, (58, 84, 168), rot=0.10)
    cv.arc(206, 600, 30, 17, 200, 340, 7, (150, 184, 240))  # mask eye curves
    cv.arc(272, 606, 30, 17, 200, 340, 7, (150, 184, 240))
    # Crescent moon embroidered on the mask (a picture, not a word).
    cv.disc(240, 592, 13, GOLD)
    cv.disc(248, 588, 11, (58, 84, 168))
    # Snore bubbles drifting up from the nose, growing as they rise.
    for x, y, r, a in ((96, 586, 13, 190), (76, 540, 19, 165),
                       (62, 484, 27, 140), (58, 416, 37, 115)):
        cv.disc(x, y, r, (214, 232, 252), alpha=a)
        cv.disc(x - r * 0.35, y - r * 0.35, r * 0.28, WHITE, alpha=200)


def draw_half_on_harness(cv):
    """One red strap buckled round the chest with jingle bells; the second
    strap unbuckled, trailing loose in the snow toward the sleigh, and
    the traces sagging slack instead of pulled taut."""
    # Buckled chest strap: a band round the torso behind the front leg.
    cv.ring(352, 682, 50, 100, 25, RED)
    for ang in (35, 75, 115, 155):
        a = math.radians(ang)
        x, y = 352 + 50 * math.cos(a), 682 + 100 * math.sin(a)
        cv.disc(x, y, 13, GOLD)                 # jingle bells
        cv.thick_line((x - 7, y + 5), (x + 7, y + 5), 4, (160, 112, 32))
    # Big gold buckle low on the chest band, clearly fastened.
    cv.rounded_rect(326, 756, 52, 42, 9, GOLD)
    cv.rounded_rect(338, 765, 28, 24, 6, RED_DARK)
    cv.thick_line((352, 777), (370, 777), 6, (160, 112, 32))
    # The half-on second strap: over the back, then its unbuckled end
    # dangles down the flank and flops into the snow, buckle undone.
    cv.arc(508, 684, 50, 100, 190, 350, 24, RED_DARK)
    cv.thick_bezier((560, 700), (596, 756), (574, 806), (622, 830),
                    26, RED, taper=0.9)
    cv.rounded_rect(612, 812, 48, 38, 8, GOLD)   # its buckle, undone
    cv.rounded_rect(624, 821, 24, 20, 5, SNOW)
    for x, y in ((572, 742), (588, 792)):
        cv.disc(x, y, 12, GOLD)
        cv.thick_line((x - 6, y + 5), (x + 6, y + 5), 4, (160, 112, 32))
    # Slack traces from the chest strap sagging to the sleigh front.
    cv.thick_bezier((392, 716), (500, 812), (592, 788), (650, 644),
                    11, (96, 62, 40))
    cv.thick_bezier((398, 742), (506, 842), (598, 816), (654, 670),
                    11, (116, 76, 48))
    # An untouched carrot by the pillow: the bribe that failed.
    cv.polygon([(330, 812), (424, 786), (432, 802), (344, 834)],
               (238, 124, 44))
    cv.thick_line((336, 820), (306, 800), 8, GREEN)
    cv.thick_line((340, 826), (312, 828), 8, GREEN)
    cv.thick_line((344, 830), (322, 848), 8, GREEN)


def draw_foreground_snow(cv):
    """Boot prints where Santa paced, and low drifts along the bottom."""
    for i, (x, y) in enumerate(((700, 862), (648, 892), (596, 868),
                                (544, 900), (492, 876))):
        cv.ellipse(x, y, 26, 11, SNOW_SHADE, alpha=150,
                   rot=0.25 if i % 2 else -0.25)
    cv.ellipse(120, 1010, 300, 62, WHITE, alpha=170)
    cv.ellipse(910, 1020, 320, 66, WHITE, alpha=170)
    cv.ellipse(520, 1032, 340, 58, (226, 236, 250), alpha=200)


def draw_falling_snow(cv):
    rng = random.Random(25)
    for _ in range(240):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
        cv.disc(x, y, rng.uniform(1.6, 4.6), WHITE, alpha=rng.randint(90, 210))


def render():
    cv = Canvas()
    draw_night_sky_and_snow(cv)
    draw_waiting_sleigh(cv)
    draw_santa_with_alarm_clock(cv)
    draw_sleeping_reindeer(cv)
    draw_half_on_harness(cv)
    draw_foreground_snow(cv)
    draw_falling_snow(cv)
    return cv.downsample_png()


def main():
    png = render()
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print(f"wrote {path}: {len(png)} bytes, {SIZE}x{SIZE}")


if __name__ == "__main__":
    main()
