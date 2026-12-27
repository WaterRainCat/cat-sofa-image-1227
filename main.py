"""Draw a wordless comedy picture: the cat who definitely didn't touch the sofa.

Pure standard library. The scene is rasterised at 2x and box-downsampled
to 1024x1024 for clean edges, then written as a PNG to /output/entry.png
(or ./entry.png on local runs where /output is not writable).
No text, captions or lettering anywhere in the picture: the joke is told
by a halo-wearing, wide-eyed cat sitting primly beside a sofa whose
shredded armrest, claw-marked cushions, cat-shaped dent and trail of
stuffing and fur say everything.
"""

import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = CH = W * SS
buf = bytearray(CW * CH * 3)


def S(v):
    return v * SS


def put(x, y, rgb):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = rgb


def blend(x, y, rgb, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        for k in range(3):
            buf[i + k] = int(buf[i + k] * (1 - a) + rgb[k] * a)


def rect(x0, y0, x1, y1, rgb):
    for y in range(int(S(y0)), int(S(y1))):
        for x in range(int(S(x0)), int(S(x1))):
            put(x, y, rgb)


def vgrad(x0, y0, x1, y1, top, bottom):
    for y in range(int(S(y0)), int(S(y1))):
        t = (y / SS - y0) / max(1, y1 - y0)
        rgb = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        for x in range(int(S(x0)), int(S(x1))):
            put(x, y, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0, alpha=1.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    for y in range(int(S(cy - R)), int(S(cy + R)) + 1):
        for x in range(int(S(cx - R)), int(S(cx + R)) + 1):
            dx, dy = x / SS - cx, y / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                if alpha >= 1.0:
                    put(x, y, rgb)
                else:
                    blend(x, y, rgb, alpha)


def circle(cx, cy, r, rgb, alpha=1.0):
    ellipse(cx, cy, r, r, rgb, 0.0, alpha)


def rrect(x0, y0, x1, y1, r, rgb, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, rgb) if alpha >= 1 else None
    for yy in range(int(S(y0)), int(S(y1))):
        for xx in range(int(S(x0)), int(S(x1))):
            px, py = xx / SS, yy / SS
            qx = min(max(px, x0 + r), x1 - r)
            qy = min(max(py, y0 + r), y1 - r)
            if (px - qx) ** 2 + (py - qy) ** 2 <= r * r:
                if alpha >= 1.0:
                    put(xx, yy, rgb)
                else:
                    blend(xx, yy, rgb, alpha)


def polygon(points, rgb, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(S(min(ys))), int(S(max(ys))) + 1):
        py = y / SS
        nodes = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= py < y1) or (y1 <= py < y0):
                nodes.append(x0 + (py - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(S(nodes[i])), int(S(nodes[i + 1])) + 1):
                if alpha >= 1.0:
                    put(x, y, rgb)
                else:
                    blend(x, y, rgb, alpha)


def line(x0, y0, x1, y1, width, rgb, alpha=1.0):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * SS * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, rgb, alpha)


def arc(cx, cy, r, a0, a1, width, rgb, alpha=1.0, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r * SS))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + ry * math.sin(a), width / 2, rgb, alpha)


def curve(p0, p1, p2, width, rgb, alpha=1.0):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, width, rgb, alpha)
        prev = (x, y)


# palette
WALL_T, WALL_B = (250, 228, 196), (240, 205, 164)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 64)
RUG = (196, 84, 78)
RUG_D = (168, 64, 62)
SOFA = (38, 128, 134)
SOFA_L = (62, 156, 160)
SOFA_D = (26, 96, 104)
SOFA_DD = (18, 72, 82)
CREAM = (252, 246, 228)
STUFF = (255, 252, 240)
CAT = (244, 150, 62)
CAT_D = (214, 112, 40)
CAT_L = (252, 196, 130)
PINK = (248, 150, 158)
INK = (52, 36, 30)


def room():
    vgrad(0, 0, 1024, 760, WALL_T, WALL_B)
    rect(0, 742, 1024, 758, (222, 182, 140))          # skirting board
    vgrad(0, 758, 1024, 1024, FLOOR, FLOOR_D)
    for i in range(7):                                 # floorboards
        y = 786 + i * 36
        line(0, y, 1024, y, 3, (138, 92, 56), alpha=0.55)
    for x in range(90, 1024, 190):
        line(x, 758, x - 46, 1024, 3, (138, 92, 56), alpha=0.35)
    # rug under cat and sofa
    ellipse(540, 918, 480, 96, RUG_D)
    ellipse(540, 910, 462, 88, RUG)
    ellipse(540, 910, 400, 70, (206, 100, 92))
    ellipse(540, 910, 330, 52, RUG)
    # crooked picture frame on the wall (knocked askew, of course)
    for dx, dy, col in [(0, 0, (120, 80, 48))]:
        polygon([(646, 96), (856, 76), (868, 238), (656, 258)], col)
        polygon([(664, 114), (840, 96), (850, 222), (672, 240)], (196, 226, 232))
        circle(796, 140, 26, (250, 204, 92))           # sun in the picture
        polygon([(672, 240), (740, 160), (800, 240)], (110, 168, 110))
        polygon([(750, 238), (812, 172), (850, 222)], (88, 146, 96))
    # window light patch + small wall clock, hands nowhere near feeding time
    polygon([(60, 60), (300, 60), (380, 742), (60, 742)], (255, 244, 205), alpha=0.20)
    circle(952, 128, 52, (120, 80, 48))
    circle(952, 128, 44, CREAM)
    line(952, 128, 952, 98, 7, INK)
    line(952, 128, 978, 140, 7, INK)
    circle(952, 128, 6, INK)
    # floor lamp behind the sofa's far end, shade tilted
    line(972, 300, 972, 742, 10, (96, 70, 52))
    ellipse(972, 748, 44, 12, (96, 70, 52))
    polygon([(916, 196), (1006, 178), (1022, 292), (902, 308)], (250, 196, 104))
    polygon([(916, 196), (1006, 178), (1012, 226), (910, 242)], (252, 214, 140))


def claw_slashes(cx, cy, scale=1.0, angle=0.5, col=(240, 248, 240)):
    """Three parallel torn slashes: dark rip, pale stuffing showing through,
    a little fabric flap peeling off each one. The smoking gun."""
    for i, ln in ((-1, 0.82), (0, 1.0), (1, 0.9)):
        ox = i * 24 * scale * math.cos(angle)
        oy = -i * 24 * scale * math.sin(angle)
        dx, dy = math.sin(angle), math.cos(angle)
        x0, y0 = cx + ox - 36 * ln * scale * dx, cy + oy - 36 * ln * scale * dy
        x1, y1 = cx + ox + 38 * ln * scale * dx, cy + oy + 38 * ln * scale * dy
        mx, my = (x0 + x1) / 2 + 7 * scale * math.cos(angle), (y0 + y1) / 2 - 7 * scale * math.sin(angle)
        curve((x0 + 3, y0 + 3), (mx + 3, my + 3), (x1 + 3, y1 + 3), 11 * scale, SOFA_DD)
        curve((x0, y0), (mx, my), (x1, y1), 7.5 * scale, col)
        curve((x0, y0), (mx, my), (x1, y1), 3 * scale, (255, 255, 255))
        # peeled fabric flap hanging off the rip
        polygon([(mx, my), (mx + 20 * scale * math.cos(angle), my - 20 * scale * math.sin(angle) + 10 * scale),
                 (mx + 4 * scale, my + 26 * scale)], SOFA_L)


def stuffing_puff(cx, cy, r):
    for dx, dy, rr in [(0, 0, r), (-r * 0.7, r * 0.25, r * 0.68),
                       (r * 0.72, r * 0.2, r * 0.72), (-r * 0.3, -r * 0.55, r * 0.6),
                       (r * 0.38, -r * 0.5, r * 0.58)]:
        circle(cx + dx, cy + dy, rr, (226, 218, 196))
    for dx, dy, rr in [(0, -3, r * 0.92), (-r * 0.66, r * 0.14, r * 0.6),
                       (r * 0.68, r * 0.1, r * 0.64), (r * 0.1, -r * 0.55, r * 0.55)]:
        circle(cx + dx, cy + dy, rr, STUFF)


def fur_tuft(cx, cy, col=CAT, scale=1.0, flip=1):
    """A little fan of shed orange hairs stuck to the upholstery.

    Strands stay in a narrow, mostly-parallel fan rising from one base
    point, in alternating orange / pale-orange, so at thumbnail size it
    reads as a clump of shed fur rather than a star or a spider."""
    # Wispy strands lying mostly flat, swept sideways as shed fur
    # settles, with no base blob: an upright fan reads as a tiny plant.
    for i, (dy, ln, lift) in enumerate(((-7, 0.8, 6), (-3.5, 1.05, 9),
                                        (0, 1.2, 7), (3.5, 1.0, 4),
                                        (7, 0.75, 2))):
        x1 = cx + flip * 30 * ln * scale
        curve((cx - flip * 14 * scale, cy + dy * scale),
              (cx + flip * 4 * scale, cy + (dy - lift) * scale),
              (x1, cy + (dy - lift * 0.4) * scale), 2.6 * scale,
              CAT_L if i % 2 else col, alpha=0.95)


def paw_print(cx, cy, scale=1.0, rot=0.0, alpha=0.55, col=CAT_D):
    """One dusty paw print: main pad plus four toe beans."""
    cr, sr = math.cos(rot), math.sin(rot)

    def place(dx, dy, rx, ry):
        ellipse(cx + (dx * cr - dy * sr) * scale,
                cy + (dx * sr + dy * cr) * scale,
                rx * scale, ry * scale, col, rot=rot, alpha=alpha)

    place(0, 4, 11, 8)
    for dx, dy in ((-13, -6), (-4.5, -11), (4.5, -11), (13, -6)):
        place(dx, dy, 4.2, 5.5)


def sparkle(cx, cy, r):
    """A four-point innocence sparkle around the halo."""
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], (255, 226, 130), alpha=0.95)


def sofa():
    # shadow, legs
    ellipse(668, 884, 330, 40, (90, 52, 34), alpha=0.35)
    for x in (408, 896):
        polygon([(x, 820), (x + 26, 820), (x + 20, 878), (x + 4, 878)], (96, 62, 40))
    # backrest
    rrect(392, 318, 956, 640, 54, SOFA_D)
    rrect(392, 318, 956, 600, 54, SOFA)
    # back cushions (right one slumped, left one mauled)
    rrect(452, 352, 668, 596, 42, SOFA_L)
    rrect(452, 352, 668, 560, 42, (74, 168, 170))
    polygon([(692, 380), (912, 356), (924, 590), (700, 612)], SOFA_L)
    polygon([(692, 380), (912, 356), (918, 540), (700, 562)], (74, 168, 170))
    for cx in (560, 806):                              # cushion buttons, subtle
        for cy in (430, 510):
            circle(cx, cy, 7, SOFA_D, alpha=0.65)
            circle(cx - 2, cy - 2, 3, SOFA_L, alpha=0.8)
    claw_slashes(560, 452, 1.15, 0.55)
    claw_slashes(640, 540, 0.8, -0.4)
    fur_tuft(500, 560, scale=1.1)
    fur_tuft(862, 470, scale=1.0, flip=-1)
    # seat base + seat cushions
    rrect(392, 596, 956, 838, 44, SOFA_D)
    rrect(438, 596, 676, 716, 36, SOFA_L)
    rrect(684, 596, 922, 716, 36, SOFA_L)
    rrect(438, 596, 676, 676, 36, (82, 176, 178))
    rrect(684, 596, 922, 676, 36, (82, 176, 178))
    # cat-shaped dent pressed into the right seat cushion, fur and all
    ellipse(802, 656, 96, 40, SOFA_D, alpha=0.75)
    ellipse(802, 650, 84, 33, (30, 104, 112))
    arc(802, 652, 88, 0.15, math.pi - 0.15, 6, (96, 190, 192), alpha=0.8, ry=34)
    ellipse(758, 636, 34, 24, (30, 104, 112))          # dent's head bump
    polygon([(736, 624), (730, 600), (752, 614)], (30, 104, 112))   # ear dents
    polygon([(772, 616), (784, 596), (788, 620)], (30, 104, 112))
    fur_tuft(770, 652, scale=1.2)
    fur_tuft(838, 640, scale=1.0, flip=-1)
    fur_tuft(806, 668, scale=0.9)
    claw_slashes(540, 648, 0.9, 0.45)
    # far armrest (right), merely scratched
    rrect(884, 470, 972, 838, 46, SOFA)
    rrect(884, 470, 972, 560, 46, SOFA_L)
    claw_slashes(928, 640, 0.85, 0.5)
    # NEAR armrest (left, closest to the cat): absolutely destroyed
    rrect(356, 462, 472, 838, 48, SOFA_D)
    rrect(356, 462, 472, 838, 48, SOFA)
    rrect(356, 462, 472, 566, 48, SOFA_L)
    ellipse(414, 500, 52, 30, (86, 182, 184))
    # torn-open gash with stuffing bursting out
    polygon([(378, 560), (452, 532), (466, 640), (420, 712), (372, 660)], SOFA_DD)
    stuffing_puff(422, 596, 38)
    stuffing_puff(400, 664, 31)
    stuffing_puff(448, 652, 25)
    polygon([(372, 584), (398, 576), (386, 648), (366, 632)], SOFA_L)  # torn flap
    claw_slashes(414, 770, 1.05, 0.5)
    claw_slashes(404, 512, 0.7, -0.35)
    # loose threads dangling from the gash
    curve((396, 690), (380, 748), (398, 792), 4, CREAM)
    curve((436, 700), (452, 752), (438, 800), 4, CREAM)
    curve((414, 712), (404, 760), (420, 806), 3, (240, 228, 200))
    fur_tuft(452, 560, scale=1.2, flip=-1)
    # throw pillow knocked sideways and slumped down onto the seat
    # (resting on it with a contact shadow, not levitating), corner
    # chewed open, with a paw print pressed into its middle
    ellipse(626, 694, 82, 16, SOFA_DD, alpha=0.45)
    polygon([(548, 578), (656, 546), (698, 656), (588, 690)], (238, 150, 92))
    polygon([(560, 588), (646, 560), (682, 646), (598, 676)], (248, 172, 112))
    paw_print(622, 618, scale=1.15, rot=0.35, alpha=0.6)
    stuffing_puff(694, 656, 16)
    fur_tuft(588, 600, scale=0.9)
    # toppled cushion on the floor in front, clawed, stuffing spilling
    ellipse(660, 902, 150, 34, (90, 52, 34), alpha=0.30)
    polygon([(528, 872), (700, 824), (806, 884), (640, 936), (540, 920)], SOFA)
    polygon([(528, 872), (700, 824), (806, 884), (724, 906), (580, 902)], SOFA_L)
    # piping seam + centre button so it reads as a cushion, not a book
    line(548, 878, 698, 840, 5, SOFA_D, alpha=0.8)
    line(698, 840, 788, 886, 5, SOFA_D, alpha=0.8)
    circle(668, 876, 8, SOFA_D)
    circle(665, 873, 3, SOFA_L)
    claw_slashes(664, 872, 1.0, 0.6)
    stuffing_puff(780, 900, 30)
    stuffing_puff(560, 916, 24)
    fur_tuft(620, 892, scale=1.0)
    # stuffing + fur trail across the floor, leading straight to the cat
    for cx, cy, r in [(470, 880, 22), (404, 902, 18), (338, 884, 15), (292, 912, 13)]:
        stuffing_puff(cx, cy, r)
    for cx, cy in [(500, 836), (430, 858), (356, 842), (306, 868), (742, 800), (856, 824)]:
        fur_tuft(cx, cy, scale=0.95)
    # ...and a trail of dusty paw prints across the rug, walking away
    # from the wrecked armrest and ending right at the cat's own paws:
    # the getaway route, readable even at thumbnail size
    # pale dusty prints (stuffing dust on the paws) so they show on
    # the red rug, striding from the armrest toward the cat
    for px, py, rot in [(482, 904, -1.25), (428, 928, -1.5), (370, 906, -1.3),
                        (320, 930, -1.55)]:
        paw_print(px, py, scale=1.2, rot=rot, alpha=0.85,
                  col=(255, 220, 178))


def cat():
    cx = 196
    ellipse(cx + 6, 902, 132, 30, (90, 52, 34), alpha=0.32)   # shadow
    # tail curled primly around the front, tip twitching (striped)
    curve((cx + 92, 838), (cx + 168, 884), (cx + 66, 912), 40, CAT)
    curve((cx + 66, 912), (cx - 30, 928), (cx - 104, 900), 38, CAT)
    for tx, ty in [(cx + 118, 878), (cx + 52, 910), (cx - 22, 916), (cx - 84, 902)]:
        line(tx, ty - 16, tx + 8, ty + 16, 13, CAT_D)
    ellipse(cx - 104, 898, 26, 20, CAT_L)                      # tail tip
    # sitting body: a neat pear, paws together like a choirboy
    ellipse(cx, 742, 112, 158, CAT)
    ellipse(cx, 776, 74, 112, CAT_L)                           # cream chest/belly
    for sx, sy, a in [(-96, 700, 0.5), (-104, 772, 0.35), (96, 700, -0.5), (104, 772, -0.35)]:
        line(cx + sx, sy, cx + sx * 0.72, sy + 26, 14, CAT_D, alpha=0.85)
    # haunches + back feet peeking out
    ellipse(cx - 104, 856, 46, 34, CAT, rot=0.4)
    ellipse(cx + 104, 856, 46, 34, CAT, rot=-0.4)
    ellipse(cx - 118, 892, 40, 20, CAT_L)
    ellipse(cx + 118, 892, 40, 20, CAT_L)
    for fx in (cx - 132, cx - 112, cx + 104, cx + 124):
        line(fx, 882, fx, 900, 4, CAT_D)
    # front legs straight down, paws side by side, very proper
    rrect(cx - 52, 742, cx - 6, 896, 22, CAT)
    rrect(cx + 6, 742, cx + 52, 896, 22, CAT)
    line(cx - 48, 770, cx - 48, 872, 7, CAT_D, alpha=0.45)   # leg shading
    line(cx + 48, 770, cx + 48, 872, 7, CAT_D, alpha=0.45)
    line(cx, 756, cx, 884, 5, CAT_D, alpha=0.35)
    ellipse(cx, 656, 40, 22, CAT_L)                          # soft chest ruff
    ellipse(cx - 29, 894, 30, 19, CAT_L)
    ellipse(cx + 29, 894, 30, 19, CAT_L)
    for fx in (cx - 40, cx - 20, cx + 18, cx + 38):
        line(fx, 886, fx, 902, 4, CAT_D)
    # ...except the right paw is wearing a clump of sofa stuffing,
    # with the thread still attached, trailing back to the armrest.
    # Drawn thick (with a dark under-stroke) so the smoking gun
    # survives thumbnail size.
    curve((cx + 44, 886), (330, 858), (398, 802), 9, (150, 104, 64), alpha=0.55)
    curve((cx + 44, 884), (330, 854), (398, 798), 6, CREAM)
    stuffing_puff(cx + 48, 878, 26)
    # ears: upright and alert (the picture of innocence)
    polygon([(cx - 96, 512), (cx - 118, 392), (cx - 26, 452)], CAT)
    polygon([(cx + 96, 512), (cx + 118, 392), (cx + 26, 452)], CAT)
    polygon([(cx - 88, 492), (cx - 102, 420), (cx - 44, 458)], PINK)
    polygon([(cx + 88, 492), (cx + 102, 420), (cx + 44, 458)], PINK)
    # head
    ellipse(cx, 540, 118, 104, CAT)
    ellipse(cx, 586, 66, 48, CAT_L)                            # muzzle
    for sx in (-38, 0, 38):                                    # forehead stripes
        line(cx + sx, 446, cx + sx * 0.8, 486, 13, CAT_D, alpha=0.9)
    for sx, sy in [(-108, 556), (108, 556), (-102, 596), (102, 596)]:
        line(cx + sx, sy, cx + sx * 0.78, sy + 8, 11, CAT_D, alpha=0.8)
    # a tuft of stuffing stuck on top of the head, unnoticed
    stuffing_puff(cx + 58, 448, 20)
    # halo, floating at a slightly guilty tilt: a soft glow, a thick
    # gold ring and innocence sparkles, so the "angel" half of the joke
    # reads instantly at thumbnail size against the pale wall
    arc(cx, 372, 66, 0, math.tau, 34, (255, 226, 140), alpha=0.35, ry=24)
    arc(cx, 372, 62, 0, math.tau, 17, (244, 190, 64), ry=20)
    arc(cx, 372, 62, 0, math.tau, 7, (255, 238, 170), ry=20)
    sparkle(cx - 104, 330, 20)
    sparkle(cx + 108, 318, 15)
    sparkle(cx + 88, 392, 12)
    # HUGE innocent eyes, gazing up and away from the sofa
    for ex in (cx - 46, cx + 46):
        ellipse(ex, 532, 30, 36, (255, 255, 255))
        circle(ex - 9, 518, 17, (70, 160, 90))                 # iris, looking up-left
        circle(ex - 9, 518, 9, INK)
        circle(ex - 15, 510, 6, (255, 255, 255))
        circle(ex - 3, 526, 3.5, (255, 255, 255))
        arc(ex, 528, 31, math.pi * 1.08, math.pi * 1.92, 6, INK, ry=37)  # upper lid
    # raised brows: who, me?
    arc(cx - 48, 486, 30, math.pi * 1.15, math.pi * 1.85, 7, CAT_D, ry=16)
    arc(cx + 48, 486, 30, math.pi * 1.15, math.pi * 1.85, 7, CAT_D, ry=16)
    # tiny nose, tiny 'o' mouth, blush
    polygon([(cx - 11, 574), (cx + 11, 574), (cx, 588)], (232, 110, 122))
    ellipse(cx, 606, 9, 11, (150, 70, 66))
    ellipse(cx, 608, 5, 6, (196, 110, 104))
    ellipse(cx - 84, 592, 24, 13, PINK, alpha=0.55)
    ellipse(cx + 84, 592, 24, 13, PINK, alpha=0.55)
    # whiskers, all present and correct
    for sgn in (-1, 1):
        for dy, tilt in [(-12, -16), (2, 0), (16, 16)]:
            line(cx + sgn * 52, 584 + dy, cx + sgn * 148, 584 + dy + tilt,
                 4, (255, 252, 244), alpha=0.95)
    # one sweat drop sliding down beside the ear: the only crack in
    # the performance (kept close to the head so it reads as the cat's)
    polygon([(cx + 122, 462), (cx + 104, 508), (cx + 140, 508)], (110, 188, 230))
    circle(cx + 122, 504, 18, (110, 188, 230))
    circle(cx + 115, 497, 7, (220, 242, 252))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            raw += bytes((acc[0] // 4, acc[1] // 4, acc[2] // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    room()
    sofa()
    cat()
    # Gate: exactly 1024x1024, at most 1 MiB (checked after encoding).
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.access("/output", os.W_OK) else ".")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    assert size <= 1_048_576, size
    print(f"{W}x{H} PNG, {size} bytes -> {path}")


if __name__ == "__main__":
    main()
