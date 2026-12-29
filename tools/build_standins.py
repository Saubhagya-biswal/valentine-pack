"""Draws the vector stand-in illustrations (used until Gemini artwork exists).

Writes SVG files, then PDF (sharp vector, used on the cards) and PNG files with
rsvg-convert. Normal users never need to run this: the finished files ship with the project.
"""
import colorsys
import re
import shutil
import subprocess
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parents[1] / "assets/illustrations/standin"
NAVY = "#203354"


def grad(i, a, b, kind="linear"):
    if kind == "radial":
        return (f'<radialGradient id="{i}" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="{a}"/>'
                f'<stop offset="1" stop-color="{b}"/></radialGradient>')
    return (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient>')


def eye(x, y, r=46, iris="#7A4A2B", look=(0, 0)):
    lx, ly = look
    return (f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*1.18}" fill="#1E2A44"/>'
            f'<ellipse cx="{x+lx}" cy="{y+r*.42+ly}" rx="{r*.68}" ry="{r*.6}" fill="{iris}"/>'
            f'<ellipse cx="{x+lx*.6}" cy="{y+r*.1+ly*.6}" rx="{r*.5}" ry="{r*.56}" fill="#1E2A44"/>'
            f'<circle cx="{x-r*.32}" cy="{y-r*.46}" r="{r*.34}" fill="#fff"/>'
            f'<circle cx="{x+r*.38}" cy="{y+r*.42}" r="{r*.17}" fill="#fff"/>')


def cheek(x, y, r=40, c="#FF8E7A"):
    return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*.66}" fill="{c}" opacity=".85"/>'


def mouth(x, y, w=60, h=52, line="#7A2B33"):
    return (f'<path d="M{x-w} {y} Q{x} {y+h*.42} {x+w} {y} Q{x+w*.86} {y+h*1.5} {x} {y+h*1.55} '
            f'Q{x-w*.86} {y+h*1.5} {x-w} {y}Z" fill="#8E3140" stroke="{line}" stroke-width="8" stroke-linejoin="round"/>'
            f'<path d="M{x-w*.55} {y+h*1.18} Q{x} {y+h*.6} {x+w*.55} {y+h*1.18} Q{x} {y+h*1.72} {x-w*.55} {y+h*1.18}Z" fill="#FF8C8C"/>')


def svg(w, h, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{defs}</defs>{body}</svg>')


def dino():
    L = "#22785F"
    st = f'stroke="{L}" stroke-width="11" stroke-linejoin="round" stroke-linecap="round"'
    head = "M250 330 C240 170 370 80 510 84 C660 88 770 180 764 330 C830 372 822 520 700 556 C600 588 410 588 310 556 C190 520 184 372 250 330Z"
    body = "M372 520 C318 610 296 730 330 820 C360 900 640 900 672 820 C706 730 684 610 630 520Z"
    tail = "M640 700 C740 740 800 700 822 610 C832 566 890 572 900 622 C920 760 800 880 640 850Z"
    d = (grad("g", "#5BE3A9", "#1DB57E") + grad("o", "#FFB56B", "#FF7B45") + grad("bl", "#FFF9D6", "#FFE9A0") +
         grad("bp", "#FFC24D", "#F0922E") + f'<clipPath id="h"><path d="{head}"/></clipPath><clipPath id="b"><path d="{body}"/></clipPath>'
         f'<clipPath id="t"><path d="{tail}"/></clipPath>')
    spike = lambda x, y, r, s=1: (f'<path transform="translate({x} {y}) rotate({r}) scale({s})" d="M-52 26 C-40 -30 -16 -76 0 -78 C16 -76 40 -30 52 26Z" '
                                 f'fill="url(#o)" stroke="#C24E22" stroke-width="10" stroke-linejoin="round"/>')
    b = '<ellipse cx="510" cy="930" rx="300" ry="30" fill="#1F6B55" opacity=".18"/>'
    b += spike(850, 742, 118, .62) + spike(792, 822, 142, .62)
    b += f'<path d="{tail}" fill="url(#g)" {st}/><g clip-path="url(#t)"><path d="M620 880 C790 890 900 760 890 600 L960 620 L930 900Z" fill="#2FA680" opacity=".45"/></g>'
    # backpack behind
    b += '<path d="M268 560 C224 566 214 610 218 700 C222 780 250 806 330 800 L370 560Z" fill="url(#bp)" stroke="#A85D16" stroke-width="11" stroke-linejoin="round"/>'
    b += '<rect x="222" y="672" width="70" height="78" rx="18" fill="#FFD98A" stroke="#A85D16" stroke-width="9"/>'
    b += '<rect x="226" y="520" width="112" height="50" rx="25" fill="#7FB6FF" stroke="#2C5FAE" stroke-width="9"/><path d="M262 522v46M300 522v46" stroke="#2C5FAE" stroke-width="8"/>'
    # legs
    for x in (392, 610):
        b += (f'<path d="M{x-74} 800 C{x-84} 900 {x-92} 924 {x-60} 930 L{x+66} 930 C{x+92} 924 {x+80} 890 {x+70} 800Z" fill="url(#g)" {st}/>')
        for t in (-34, 2, 38):
            b += f'<ellipse cx="{x+t}" cy="918" rx="14" ry="11" fill="#FFF6D0"/>'
    b += f'<path d="{body}" fill="url(#g)" {st}/>'
    b += '<g clip-path="url(#b)"><ellipse cx="502" cy="750" rx="126" ry="172" fill="url(#bl)"/>'
    for y in (690, 748, 806):
        b += f'<path d="M412 {y} Q502 {y+26} 592 {y}" stroke="#EBCB70" stroke-width="8" fill="none" stroke-linecap="round"/>'
    b += '<path d="M330 540 Q500 640 690 540 L690 590 Q500 684 330 600Z" fill="#23906E" opacity=".35"/></g>'
    # straps
    b += '<path d="M392 560 C366 640 366 700 384 764" stroke="#A85D16" stroke-width="44" fill="none" stroke-linecap="round"/><path d="M392 560 C366 640 366 700 384 764" stroke="#FFB545" stroke-width="26" fill="none" stroke-linecap="round"/>'
    b += '<path d="M614 560 C642 640 642 700 622 764" stroke="#A85D16" stroke-width="44" fill="none" stroke-linecap="round"/><path d="M614 560 C642 640 642 700 622 764" stroke="#FFB545" stroke-width="26" fill="none" stroke-linecap="round"/>'
    # arms: left raised, right on strap
    b += f'<path d="M352 640 C286 640 220 586 176 500 C156 456 208 426 236 462 C276 522 320 560 384 572" fill="url(#g)" {st}/>'
    b += f'<path d="M652 580 C722 590 758 640 726 688 C704 720 664 706 636 690" fill="url(#g)" {st}/>'
    b += spike(352, 128, -30, .86) + spike(508, 84, 0, 1.08) + spike(664, 132, 30, .86)
    b += f'<path d="{head}" fill="url(#g)" {st}/><g clip-path="url(#h)">'
    b += '<path d="M190 470 C300 600 700 610 830 440 L830 620 L190 620Z" fill="#2FA680" opacity=".32"/>'
    b += '<ellipse cx="402" cy="176" rx="92" ry="42" transform="rotate(-24 402 176)" fill="#fff" opacity=".4"/>'
    b += '<ellipse cx="507" cy="478" rx="205" ry="104" fill="#C4F7DD"/>'
    for x, y, r in ((610, 170, 17), (652, 208, 12), (590, 214, 10)):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#2FA680" opacity=".55"/>'
    b += '</g>' + eye(372, 330, 58, "#2F7F6B", (4, 0)) + eye(642, 330, 58, "#2F7F6B", (4, 0))
    b += '<path d="M318 236 Q356 206 398 228M616 228 Q658 206 696 236" stroke="#22785F" stroke-width="11" fill="none" stroke-linecap="round"/>'
    b += '<ellipse cx="478" cy="408" rx="9" ry="7" fill="#22785F"/><ellipse cx="536" cy="408" rx="9" ry="7" fill="#22785F"/>'
    b += cheek(278, 436, 44) + cheek(738, 436, 44) + mouth(507, 446, 78, 50)
    b += '<path d="M456 460 l14 20 14-14z" fill="#fff"/><path d="M530 466 l14 14 14-20z" fill="#fff"/>'
    return svg(1000, 1000, d, f'<g transform="translate(24 34) scale(.955)">{b}</g>')


def planet(cx, cy, r, a, b, line, ring=None, i="p"):
    d = grad(i, a, b, "radial") + f'<clipPath id="{i}c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
    s = ""
    if ring:
        s += f'<path d="M{cx-r*1.62} {cy+r*.32} A{r*1.7} {r*.46} -14 0 1 {cx+r*1.62} {cy-r*.46}" fill="none" stroke="{line}" stroke-width="{r*.34}"/><path d="M{cx-r*1.62} {cy+r*.32} A{r*1.7} {r*.46} -14 0 1 {cx+r*1.62} {cy-r*.46}" fill="none" stroke="{ring}" stroke-width="{r*.2}"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{i})" stroke="{line}" stroke-width="10"/><g clip-path="url(#{i}c)">'
    s += f'<path d="M{cx-r*1.1} {cy-r*.1} Q{cx} {cy+r*.35} {cx+r*1.1} {cy-r*.25} L{cx+r*1.1} {cy+r*.05} Q{cx} {cy+r*.7} {cx-r*1.1} {cy+r*.22}Z" fill="#fff" opacity=".28"/>'
    s += f'<ellipse cx="{cx-r*.38}" cy="{cy-r*.52}" rx="{r*.28}" ry="{r*.15}" transform="rotate(-30 {cx-r*.38} {cy-r*.52})" fill="#fff" opacity=".6"/></g>'
    if ring:
        s += f'<path d="M{cx-r*1.62} {cy+r*.32} A{r*1.7} {r*.46} -14 0 0 {cx+r*1.62} {cy-r*.46}" fill="none" stroke="{line}" stroke-width="{r*.34}" stroke-linecap="round"/><path d="M{cx-r*1.62} {cy+r*.32} A{r*1.7} {r*.46} -14 0 0 {cx+r*1.62} {cy-r*.46}" fill="none" stroke="{ring}" stroke-width="{r*.2}" stroke-linecap="round"/>'
    return d, s


def astronaut():
    L = "#3A4C86"
    st = f'stroke="{L}" stroke-width="11" stroke-linejoin="round" stroke-linecap="round"'
    d1, p1 = planet(1130, 640, 150, "#FFE58A", "#FF9A4D", "#B65B1E", "#FF795A", "p1")
    d = d1 + (grad("su", "#FFFFFF", "#D5E0FF") + grad("vi", "#5FA6FF", "#2C5FC4") + grad("sk", "#FFDDBD", "#F7BC92") +
              grad("al", "#C9F58E", "#6CCB6A") + '<clipPath id="f"><ellipse cx="590" cy="318" rx="196" ry="168"/></clipPath>')
    b = '<path d="M110 830 C240 850 330 800 398 706" stroke="#FFD84D" stroke-width="26" fill="none" stroke-linecap="round" stroke-dasharray="4 52"/>'
    b += p1
    # alien sits on planet
    a = '<path d="M1080 330 C1060 270 1046 250 1030 226M1180 330 C1196 270 1212 254 1226 232" stroke="#3E8A45" stroke-width="13" fill="none" stroke-linecap="round"/>'
    a += '<circle cx="1026" cy="216" r="24" fill="#FFD84D" stroke="#B98A12" stroke-width="9"/><circle cx="1230" cy="222" r="24" fill="#FF8FA0" stroke="#B4475A" stroke-width="9"/>'
    a += '<path d="M1012 470 C960 460 930 430 916 396 C906 366 944 352 962 380 C980 408 1002 420 1034 424Z" fill="url(#al)" stroke="#3E8A45" stroke-width="10" stroke-linejoin="round"/>'
    a += '<path d="M1130 312 C1230 312 1272 384 1262 452 C1254 540 1200 568 1130 568 C1060 568 1006 540 998 452 C988 384 1030 312 1130 312Z" fill="url(#al)" stroke="#3E8A45" stroke-width="11"/>'
    a += '<ellipse cx="1076" cy="350" rx="34" ry="15" transform="rotate(-28 1076 350)" fill="#fff" opacity=".5"/>'
    a += eye(1078, 432, 36, "#5B3FA8") + eye(1182, 432, 36, "#5B3FA8") + cheek(1034, 488, 24) + cheek(1226, 488, 24) + mouth(1130, 486, 30, 26, "#7A2B33")
    b += a
    # astronaut, tilted
    g = '<rect x="410" y="470" width="360" height="270" rx="70" fill="#AC8BFF" stroke="#5C43AE" stroke-width="11"/>'
    g += f'<path d="M462 740 C440 800 420 850 372 884 C340 910 366 956 414 948 C500 930 556 868 574 780Z" fill="url(#su)" {st}/>'
    g += f'<path d="M620 780 C640 860 690 900 770 902 C816 902 820 848 780 836 C742 824 728 790 720 730Z" fill="url(#su)" {st}/>'
    g += '<path d="M372 884 C340 910 366 956 414 948 C446 941 472 928 494 910 L440 838 C422 858 400 872 372 884Z" fill="#FF795A" stroke="#B0432A" stroke-width="11" stroke-linejoin="round"/>'
    g += '<path d="M770 902 C816 902 820 848 780 836 C764 831 752 822 744 810 L686 872 C708 890 736 901 770 902Z" fill="#FF795A" stroke="#B0432A" stroke-width="11" stroke-linejoin="round"/>'
    g += f'<path d="M450 560 C450 490 520 470 590 470 C660 470 732 490 732 560 L738 740 C738 800 670 816 590 816 C510 816 442 800 444 740Z" fill="url(#su)" {st}/>'
    g += '<path d="M446 716 Q590 760 737 716 L737 756 Q590 802 444 756Z" fill="#388BFF" opacity=".9"/>'
    g += '<rect x="520" y="590" width="140" height="92" rx="22" fill="#DCE7FF" stroke="#3A4C86" stroke-width="9"/><circle cx="554" cy="636" r="16" fill="#FF795A"/><circle cx="594" cy="636" r="16" fill="#FFD84D"/><rect x="620" y="614" width="24" height="44" rx="10" fill="#61D9B0"/>'
    # arms
    g += f'<path d="M462 590 C390 590 330 540 290 452 L364 410 C392 470 430 494 490 500Z" fill="url(#su)" {st}/>'
    g += '<path d="M364 410 L290 452 C250 440 232 396 256 362 C262 330 300 330 306 356 C340 344 372 372 364 410Z" fill="#FFD84D" stroke="#B98A12" stroke-width="11" stroke-linejoin="round"/>'
    g += '<path d="M302 486 L392 432" stroke="#388BFF" stroke-width="22" stroke-linecap="round"/>'
    g += f'<path d="M718 500 C780 510 830 560 850 620 L776 668 C756 630 730 610 700 604Z" fill="url(#su)" {st}/>'
    g += '<path d="M776 668 L850 620 C890 634 900 684 868 712 C834 738 784 716 776 668Z" fill="#FFD84D" stroke="#B98A12" stroke-width="11" stroke-linejoin="round"/>'
    # helmet
    g += f'<circle cx="590" cy="312" r="246" fill="url(#su)" {st}/>'
    g += '<rect x="316" y="262" width="54" height="116" rx="26" fill="#FF795A" stroke="#B0432A" stroke-width="10"/><rect x="810" y="262" width="54" height="116" rx="26" fill="#FF795A" stroke="#B0432A" stroke-width="10"/>'
    g += '<ellipse cx="590" cy="318" rx="196" ry="168" fill="url(#vi)"/><g clip-path="url(#f)">'
    g += '<ellipse cx="590" cy="352" rx="160" ry="158" fill="url(#sk)"/>'
    g += '<path d="M424 330 C410 200 500 160 600 172 C720 160 774 230 756 336 C730 300 700 270 668 262 C640 290 560 300 512 268 C480 280 448 300 424 330Z" fill="#6B4027"/><path d="M596 176 C590 150 620 140 640 152" stroke="#6B4027" stroke-width="16" fill="none" stroke-linecap="round"/></g>'
    g += eye(526, 356, 40) + eye(654, 356, 40) + cheek(472, 414, 30) + cheek(708, 414, 30) + mouth(590, 408, 40, 32)
    g += f'<ellipse cx="590" cy="318" rx="196" ry="168" fill="none" stroke="{L}" stroke-width="13"/>'
    g += '<path d="M428 268 Q446 210 500 180" stroke="#fff" stroke-width="20" fill="none" stroke-linecap="round" opacity=".85"/><circle cx="418" cy="312" r="10" fill="#fff" opacity=".85"/>'
    b += f'<g transform="rotate(-9 590 540)">{g}</g>'
    return svg(1400, 1000, d, b)


def pizza():
    L = "#B5601A"
    tri = "M196 262 C300 236 700 236 804 262 C770 420 640 660 528 790 C510 812 490 812 472 790 C360 660 230 420 196 262Z"
    d = (grad("ch", "#FFE98C", "#FFC23C") + grad("cr", "#F6B25E", "#D57F2C") + grad("pp", "#FF8560", "#E2472F") +
         grad("sn", "#5AA2FF", "#2B6FE0") + f'<clipPath id="t"><path d="{tri}"/></clipPath>')
    st = f'stroke="{L}" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"'
    b = '<ellipse cx="500" cy="1136" rx="260" ry="24" fill="#8A3B1A" opacity=".18"/>'
    # legs
    b += '<path d="M446 740 C440 860 420 930 392 1040M554 740 C562 860 590 930 622 1030" stroke="#B5601A" stroke-width="44" fill="none" stroke-linecap="round"/><path d="M446 740 C440 860 420 930 392 1040M554 740 C562 860 590 930 622 1030" stroke="#FFC23C" stroke-width="22" fill="none" stroke-linecap="round"/>'
    for x, f in ((388, 1), (626, -1)):
        b += (f'<g transform="translate({x} 1070) scale({f} 1)"><path d="M56 -58 C58 -10 60 30 56 48 L-120 48 C-140 48 -140 8 -110 -4 C-70 -18 -44 -36 -36 -62Z" fill="url(#sn)" stroke="#1D4796" stroke-width="11" stroke-linejoin="round"/>'
              '<path d="M-130 34 L58 34 L56 62 L-118 62 C-134 60 -134 44 -130 34Z" fill="#fff" stroke="#1D4796" stroke-width="10" stroke-linejoin="round"/>'
              '<path d="M-62 -22 L-34 6M-36 -36 L-8 -4M-14 -22 L-44 10" stroke="#fff" stroke-width="10" stroke-linecap="round"/></g>')
    # arms
    for p in ("M262 470 C180 480 110 430 92 330", "M738 470 C830 500 880 560 800 640"):
        b += f'<path d="{p}" stroke="#B5601A" stroke-width="44" fill="none" stroke-linecap="round"/><path d="{p}" stroke="#FFC23C" stroke-width="22" fill="none" stroke-linecap="round"/>'
    b += '<path d="M58 330 C40 290 56 262 82 272 C88 236 122 238 124 270 C150 262 160 296 140 320 C132 350 74 360 58 330Z" fill="#fff" stroke="#7B8AA8" stroke-width="10" stroke-linejoin="round"/>'
    b += '<path d="M838 640 C830 684 784 700 754 676 C726 652 744 610 782 610 C816 606 842 616 838 640Z" fill="#fff" stroke="#7B8AA8" stroke-width="10" stroke-linejoin="round"/>'
    b += f'<path d="{tri}" fill="url(#ch)" {st}/><g clip-path="url(#t)">'
    b += '<path d="M804 262 C770 420 640 660 528 790 L700 800 L860 262Z" fill="#F59A25" opacity=".32" transform="translate(-34 0)"/>'
    for x, y, r in ((292, 352, 60), (706, 350, 62), (500, 716, 56)):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#pp)" stroke="#A92F1D" stroke-width="9"/><circle cx="{x-r*.3}" cy="{y-r*.3}" r="{r*.16}" fill="#FFB39A"/><circle cx="{x+r*.25}" cy="{y+r*.2}" r="{r*.13}" fill="#B93A25"/>'
    b += '</g>'
    b += '<path d="M408 318 q36 -26 70 2" stroke="#3E9A56" stroke-width="20" fill="none" stroke-linecap="round"/><path d="M532 318 q24 22 52 4" stroke="#3E9A56" stroke-width="20" fill="none" stroke-linecap="round"/>'
    # crust
    b += '<path d="M172 288 C120 270 118 188 180 160 C300 112 700 112 820 160 C882 188 880 270 828 288 C620 258 380 258 172 288Z" fill="url(#cr)" stroke="#9A5418" stroke-width="12" stroke-linejoin="round"/>'
    b += '<path d="M206 186 C330 146 560 142 700 160" stroke="#FFDCA0" stroke-width="20" fill="none" stroke-linecap="round" opacity=".8"/><path d="M744 172 l22 6" stroke="#FFDCA0" stroke-width="20" stroke-linecap="round" opacity=".8"/>'
    b += eye(416, 450, 54) + eye(584, 450, 54) + cheek(352, 530, 38, "#FF6F5A") + cheek(648, 530, 38, "#FF6F5A") + mouth(500, 526, 58, 48)
    b += '<path d="M372 366 Q404 344 440 362M560 362 Q596 344 628 366" stroke="#9A5418" stroke-width="12" fill="none" stroke-linecap="round"/>'
    return svg(960, 1180, d, b)


def small_fish(x, y, s, a, c, line, f=1):
    return (f'<g transform="translate({x} {y}) scale({s*f} {s})"><path d="M86 0 C120 -46 150 -56 166 -44 C158 -14 158 14 166 44 C150 56 120 46 86 0Z" fill="{c}" stroke="{line}" stroke-width="10" stroke-linejoin="round"/>'
            f'<path d="M-20 -60 C0 -104 46 -100 56 -52Z" fill="{c}" stroke="{line}" stroke-width="10" stroke-linejoin="round"/>'
            f'<path d="M-110 6 C-96 -64 20 -100 104 0 C20 100 -96 74 -110 6Z" fill="{a}" stroke="{line}" stroke-width="11"/>'
            f'<path d="M4 -62 Q34 0 4 62 L34 54 Q62 0 34 -54Z" fill="#fff" opacity=".55"/>'
            f'<path d="M-6 16 C20 14 34 30 26 48 C4 50 -8 36 -6 16Z" fill="{c}" stroke="{line}" stroke-width="7"/>'
            f'<circle cx="-54" cy="-12" r="22" fill="#1E2A44"/><circle cx="-61" cy="-20" r="8" fill="#fff"/><path d="M-90 24 Q-72 42 -52 28" stroke="{line}" stroke-width="9" fill="none" stroke-linecap="round"/></g>')


def shark():
    L = "#235A93"
    st = f'stroke="{L}" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"'
    body = "M250 430 C250 220 430 120 640 130 C860 140 1000 270 1090 372 C1110 400 1112 420 1090 440 C1000 590 830 690 620 690 C400 690 250 610 250 430Z"
    d = (grad("sb", "#82C9FF", "#3B8FE3") + grad("gl", "#D9FBFF", "#9BE7F2") + f'<clipPath id="b"><path d="{body}"/></clipPath>')
    b = f'<path d="M1060 400 C1130 330 1170 220 1260 200 C1296 196 1300 230 1284 264 C1262 320 1236 360 1236 404 C1236 450 1270 500 1288 560 C1296 596 1270 612 1240 600 C1160 566 1120 480 1060 414Z" fill="url(#sb)" {st}/>'
    b += f'<path d="M640 150 C660 60 730 0 800 6 C826 10 820 40 812 64 C800 110 812 160 850 200Z" fill="url(#sb)" {st}/>'
    b += f'<path d="M300 540 C200 520 140 480 112 424 C96 392 122 372 152 384 C196 402 232 414 300 412Z" fill="url(#sb)" {st}/>'
    b += f'<path d="{body}" fill="url(#sb)" {st}/><g clip-path="url(#b)">'
    b += '<path d="M230 480 C330 540 460 520 560 540 C760 580 960 520 1110 408 L1110 740 L230 740Z" fill="#F4FCFF"/><path d="M230 480 C330 540 460 520 560 540 C760 580 960 520 1110 408" stroke="#BFE6FA" stroke-width="16" fill="none"/>'
    b += '<path d="M330 700 C600 730 900 660 1100 440 L1120 740 L330 760Z" fill="#9CCDEB" opacity=".45"/>'
    b += '<ellipse cx="560" cy="186" rx="130" ry="26" transform="rotate(-8 560 186)" fill="#fff" opacity=".45"/></g>'
    b += '<path d="M790 400 q26 36 0 76M836 392 q26 38 0 80M882 392 q24 36 0 72" stroke="#235A93" stroke-width="12" fill="none" stroke-linecap="round"/>'
    # fins
    b += f'<path d="M640 560 C690 600 720 690 690 760 C676 790 648 782 630 756 C600 706 560 660 540 600Z" fill="url(#sb)" {st}/>'
    # goggles strap + lenses
    b += '<g clip-path="url(#b)"><path d="M200 330 L300 322 L300 384 L200 396Z M640 326 C760 306 860 230 910 110 L980 140 C920 280 800 366 640 388Z" fill="#FF795A" stroke="#B0432A" stroke-width="10" stroke-linejoin="round"/></g>'
    for x in (376, 570):
        b += f'<ellipse cx="{x}" cy="362" rx="98" ry="92" fill="#FFD84D" stroke="#B98A12" stroke-width="11"/><ellipse cx="{x}" cy="362" rx="74" ry="69" fill="url(#gl)" stroke="#B98A12" stroke-width="8"/>'
        b += eye(x, 366, 42, "#3F6FB5", (-4, 0)) + f'<path d="M{x-54} 338 Q{x-46} 312 {x-22} 304" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round"/>'
    b += '<path d="M462 356 Q473 344 486 356" stroke="#B98A12" stroke-width="24" fill="none" stroke-linecap="round"/>'
    b += cheek(302, 482, 36) + cheek(664, 482, 38)
    b += '<path d="M372 484 Q474 526 580 484 Q568 606 474 610 Q384 604 372 484Z" fill="#8E3140" stroke="#7A2B33" stroke-width="10" stroke-linejoin="round"/><path d="M412 572 Q474 530 540 572 Q512 612 474 610 Q436 608 412 572Z" fill="#FF8C8C"/>'
    b += '<path d="M392 494 l20 28 20-18zM452 508 l22 26 22-26zM516 504 l20 18 20-28z" fill="#fff" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>'
    b += small_fish(1180, 730, .82, "#FFB05A", "#FF795A", "#B0432A") + small_fish(130, 690, .66, "#C9B0FF", "#8F6BF0", "#5C43AE", -1)
    for x, y, r in ((160, 250, 38), (100, 160, 22), (212, 120, 15), (1000, 110, 26), (1070, 60, 16), (960, 740, 16)):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#6FD0FF"/><circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#235A93" stroke-width="7"/><circle cx="{x-r*.35}" cy="{y-r*.35}" r="{r*.2}" fill="#fff"/>'
    return svg(1340, 830, d, f'<g transform="translate(20 22) scale(.965)">{b}</g>')


def books(x, y, spec):
    s = ""
    for w, h, c, line, tilt in spec:
        s += (f'<g transform="rotate({tilt} {x+w/2} {y})"><rect x="{x}" y="{y-h}" width="{w}" height="{h}" rx="6" fill="{c}" stroke="{line}" stroke-width="6"/>'
              f'<path d="M{x+6} {y-h+22}h{w-12}M{x+6} {y-24}h{w-12}" stroke="#fff" stroke-width="7" opacity=".6"/></g>')
        x += w + 5
    return s


def detective():
    W, H = 1500, 1120
    B, G, O, Y, P = ("#5C9FFF", "#2A5DB0"), ("#74DDB8", "#24806A"), ("#FF8D70", "#B0432A"), ("#FFE27A", "#B98A12"), ("#BBA0FF", "#5C43AE")
    d = (grad("wall", "#DDF5EC", "#BFEBDC") + grad("fl", "#F3CF9B", "#E2AF70") + grad("wd", "#E9A864", "#C97F3C") +
         grad("fur", "#F7CF95", "#E3A458") + grad("ear", "#B06F36", "#8B4F22") + grad("cap", "#5B82C9", "#345596") +
         grad("sky", "#A9DCFF", "#E8F7FF") + grad("bd", "#3E8F78", "#2C705D"))
    b = f'<rect width="{W}" height="{H}" fill="url(#wall)"/>'
    for x in range(60, W, 120):
        b += f'<path d="M{x} 0V800" stroke="#fff" stroke-width="16" opacity=".32"/>'
    b += f'<rect y="800" width="{W}" height="320" fill="url(#fl)"/><rect y="784" width="{W}" height="26" fill="#fff" stroke="#9FC9BA" stroke-width="5"/>'
    for y in (880, 970, 1060):
        b += f'<path d="M0 {y}H{W}" stroke="#CF9A58" stroke-width="5" opacity=".6"/>'
    # window
    b += '<rect x="60" y="70" width="300" height="330" rx="22" fill="#fff" stroke="#8FB7D8" stroke-width="9"/><rect x="86" y="96" width="248" height="278" rx="12" fill="url(#sky)"/>'
    b += '<path d="M86 330 Q150 270 210 322 Q270 262 334 316 V374 H86Z" fill="#8FDCA9"/><path d="M130 190 q10-34 44-26 q22-32 52-6 q36-4 34 32 z" fill="#fff"/><path d="M210 96V374M86 236H334" stroke="#fff" stroke-width="15"/>'
    b += '<path d="M46 60 C80 170 76 260 40 380 L20 380 L20 60Z" fill="#FF9A80" stroke="#B0432A" stroke-width="7"/><path d="M374 60 C340 170 344 260 380 380 L402 380 L402 60Z" fill="#FF9A80" stroke="#B0432A" stroke-width="7"/><path d="M8 58H414" stroke="#C97F3C" stroke-width="18" stroke-linecap="round"/>'
    # chalkboard with drawings (no letters, no stars)
    b += '<rect x="480" y="80" width="470" height="300" rx="18" fill="url(#wd)" stroke="#8A5120" stroke-width="8"/><rect x="506" y="106" width="418" height="248" rx="8" fill="url(#bd)"/>'
    b += '<g stroke="#EAFBF4" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".9"><path d="M560 290v-70l44-40 44 40v70z M592 290v-36h24v36"/><path d="M700 290 V236 M700 236 C660 236 660 186 700 182 C740 186 740 236 700 236"/><path d="M790 200 q20-28 40 0 q20 28 40 0"/><path d="M790 250 q20-28 40 0 q20 28 40 0" stroke="#FFE27A"/></g>'
    b += '<rect x="560" y="372" width="90" height="16" rx="8" fill="#fff" stroke="#9AA" stroke-width="4"/><rect x="800" y="366" width="76" height="24" rx="8" fill="#FF8D70" stroke="#B0432A" stroke-width="5"/>'
    # shelf
    b += '<rect x="1060" y="90" width="390" height="710" rx="20" fill="url(#wd)" stroke="#8A5120" stroke-width="10"/>'
    for y in (118, 344, 570):
        b += f'<rect x="1088" y="{y}" width="334" height="200" rx="10" fill="#A9652B"/>'
    b += books(1100, 316, [(40, 150, *B, 0), (34, 170, *O, 0), (46, 136, *Y, 0), (36, 160, *G, 0), (40, 144, *P, 0)])
    b += '<circle cx="1370" cy="254" r="44" fill="#7FC4FF" stroke="#2A5DB0" stroke-width="8"/><path d="M1340 236 q24-24 44 2 q-8 26 -30 22z M1376 274 q18-10 28 4 q-12 16 -24 12z" fill="#74DDB8"/><path d="M1344 314h54M1370 298v14" stroke="#8A5120" stroke-width="12" stroke-linecap="round"/>'
    b += '<path d="M1110 542 h80 l-10 -74 h-60z" fill="#FF8D70" stroke="#B0432A" stroke-width="8" stroke-linejoin="round"/><path d="M1150 468 C1120 430 1098 430 1092 402 C1130 398 1150 424 1150 468 C1150 414 1170 384 1204 380 C1206 420 1184 444 1150 468Z" fill="#5CCB8F" stroke="#24806A" stroke-width="7" stroke-linejoin="round"/>'
    b += books(1226, 542, [(36, 150, *P, 0), (42, 166, *G, 0), (36, 140, *B, 0), (38, 158, *O, 10)])
    b += '<rect x="1100" y="700" width="150" height="34" rx="8" fill="#5C9FFF" stroke="#2A5DB0" stroke-width="7"/><rect x="1112" y="666" width="124" height="34" rx="8" fill="#FFE27A" stroke="#B98A12" stroke-width="7"/><rect x="1104" y="734" width="140" height="34" rx="8" fill="#74DDB8" stroke="#24806A" stroke-width="7"/>'
    b += '<rect x="1290" y="660" width="112" height="108" rx="16" fill="#BBA0FF" stroke="#5C43AE" stroke-width="8"/><circle cx="1346" cy="714" r="20" fill="#fff" stroke="#5C43AE" stroke-width="7"/>'
    # desk
    b += '<path d="M70 640 V950 M400 640 V950" stroke="#8A5120" stroke-width="44" stroke-linecap="round"/><path d="M70 640 V950 M400 640 V950" stroke="#D98F4C" stroke-width="26" stroke-linecap="round"/>'
    b += '<rect x="20" y="590" width="440" height="62" rx="20" fill="url(#wd)" stroke="#8A5120" stroke-width="10"/>'
    for x, c, r in ((104, "#FF8D70", -10), (134, "#5C9FFF", 0), (166, "#74DDB8", 11)):
        b += f'<g transform="rotate({r} {x} 580)"><rect x="{x-11}" y="440" width="22" height="120" fill="{c}" stroke="{NAVY}" stroke-width="5"/><path d="M{x-11} 440 L{x} 410 L{x+11} 440Z" fill="#FBE3BE" stroke="{NAVY}" stroke-width="5" stroke-linejoin="round"/></g>'
    b += '<path d="M84 506 H186 L178 590 H92Z" fill="#BBA0FF" stroke="#5C43AE" stroke-width="8" stroke-linejoin="round"/>'
    b += '<rect x="250" y="556" width="160" height="34" rx="8" fill="#FF8D70" stroke="#B0432A" stroke-width="7"/><rect x="266" y="522" width="134" height="34" rx="8" fill="#5C9FFF" stroke="#2A5DB0" stroke-width="7"/>'
    b += '<path d="M334 516 C296 522 288 470 314 460 C326 456 332 462 334 464 C338 460 346 456 356 460 C382 472 372 520 334 516Z" fill="#FF6B5E" stroke="#B0332A" stroke-width="7"/><path d="M334 462 q2-22 16-28" stroke="#8A5120" stroke-width="8" fill="none" stroke-linecap="round"/>'
    # schoolbag, blocks
    b += '<path d="M190 1040 C176 890 206 830 280 830 C354 830 386 890 372 1040Z" fill="#5C9FFF" stroke="#2A5DB0" stroke-width="10" stroke-linejoin="round"/><path d="M244 834 c0-50 72-50 72 0" fill="none" stroke="#2A5DB0" stroke-width="14"/><rect x="222" y="930" width="116" height="84" rx="18" fill="#FFE27A" stroke="#B98A12" stroke-width="8"/><path d="M222 962h116" stroke="#B98A12" stroke-width="7"/>'
    b += '<ellipse cx="770" cy="1010" rx="370" ry="78" fill="#8F7BE0" opacity=".9"/><ellipse cx="770" cy="1006" rx="320" ry="60" fill="#B7A4F7"/>'
    for x, y, c in ((1180, 930, Y), (1290, 930, O), (1236, 830, G)):
        b += f'<rect x="{x}" y="{y}" width="100" height="100" rx="16" fill="{c[0]}" stroke="{c[1]}" stroke-width="8"/>'
    b += '<circle cx="1230" cy="980" r="22" fill="#fff" opacity=".8"/><path d="M1318 1000 l22-40 22 40z" fill="#fff" opacity=".85"/><rect x="1264" y="858" width="44" height="44" rx="8" fill="#fff" opacity=".8"/>'
    # puppy
    F = "#8B4F22"
    st = f'stroke="{F}" stroke-width="11" stroke-linejoin="round" stroke-linecap="round"'
    p = f'<path d="M900 900 C980 900 1010 840 990 780 C984 756 952 764 956 790 C960 826 930 846 880 850Z" fill="url(#fur)" {st}/>'
    p += f'<path d="M640 700 C600 800 600 930 640 990 C690 1020 850 1020 900 990 C940 930 936 800 900 700Z" fill="url(#fur)" {st}/><ellipse cx="770" cy="880" rx="86" ry="112" fill="#FFF3DC"/>'
    p += '<path d="M640 706 C720 760 820 760 902 706 L914 760 C830 812 710 812 628 760Z" fill="#FF795A" stroke="#B0432A" stroke-width="10" stroke-linejoin="round"/><path d="M836 776 l64 70 -44 14 -52-70z" fill="#FF795A" stroke="#B0432A" stroke-width="10" stroke-linejoin="round"/>'
    for x in (680, 862):
        p += f'<ellipse cx="{x}" cy="1000" rx="74" ry="40" fill="#FFF3DC" {st}/><path d="M{x-20} 1002v22M{x+16} 1002v22" stroke="{F}" stroke-width="8" stroke-linecap="round"/>'
    p += f'<path d="M560 452 C470 450 440 560 470 660 C486 706 552 700 570 640Z" fill="url(#ear)" stroke="#5F3413" stroke-width="11" stroke-linejoin="round"/><path d="M980 452 C1070 450 1096 560 1068 660 C1052 706 988 700 970 640Z" fill="url(#ear)" stroke="#5F3413" stroke-width="11" stroke-linejoin="round"/>'
    p += f'<path d="M770 400 C920 400 1000 480 1000 580 C1000 690 900 746 770 746 C640 746 540 690 540 580 C540 480 620 400 770 400Z" fill="url(#fur)" {st}/>'
    p += '<ellipse cx="866" cy="556" rx="80" ry="86" fill="#B06F36" opacity=".75"/><ellipse cx="770" cy="664" rx="112" ry="70" fill="#FFF3DC"/>'
    p += eye(672, 566, 48) + eye(866, 566, 48) + cheek(600, 652, 36) + cheek(940, 652, 36)
    p += '<path d="M734 620 Q770 602 806 620 Q802 654 770 658 Q738 654 734 620Z" fill="#4A2C1C"/><ellipse cx="758" cy="624" rx="11" ry="6" fill="#fff" opacity=".7"/><path d="M770 658v16" stroke="#4A2C1C" stroke-width="8"/>' + mouth(770, 674, 40, 26)
    # cap
    p += '<path d="M566 452 C560 330 660 280 772 280 C884 280 980 330 974 452 C880 408 660 408 566 452Z" fill="url(#cap)" stroke="#203354" stroke-width="11" stroke-linejoin="round"/>'
    p += '<path d="M660 412 C664 350 700 300 762 282M880 412 C876 350 844 300 782 282M590 372 C700 330 840 330 952 372" stroke="#8FB0EA" stroke-width="9" fill="none" opacity=".8"/>'
    p += '<path d="M560 456 C660 400 880 400 980 456 C1000 486 976 500 950 490 C850 452 690 452 590 490 C564 500 540 486 560 456Z" fill="#345596" stroke="#203354" stroke-width="11" stroke-linejoin="round"/><circle cx="772" cy="278" r="22" fill="#FF795A" stroke="#B0432A" stroke-width="9"/>'
    # paw + magnifier
    p += '<path d="M548 838 L470 930" stroke="#8A5120" stroke-width="42" stroke-linecap="round"/><path d="M548 838 L470 930" stroke="#D98F4C" stroke-width="22" stroke-linecap="round"/>'
    p += '<g transform="translate(-20 10)"><circle cx="594" cy="752" r="0"/></g>'
    p = p.replace('<g transform="translate(-20 10)"><circle cx="594" cy="752" r="0"/></g>', "")
    p += f'<path d="M640 760 C590 770 540 800 510 850 C494 886 540 914 570 890 C600 866 630 860 660 858Z" fill="url(#fur)" {st}/>'
    p += '<circle cx="440" cy="966" r="0"/>'.replace('<circle cx="440" cy="966" r="0"/>', "")
    p += '<circle cx="426" cy="984" r="74" fill="#DDF6FF" opacity=".55"/><circle cx="426" cy="984" r="74" fill="none" stroke="#203354" stroke-width="32"/><circle cx="426" cy="984" r="74" fill="none" stroke="#61D9B0" stroke-width="16"/><path d="M386 962 Q398 936 426 932" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round"/>'
    b += p
    return svg(W, H, d, b)


OUTLINES = ("#22785F #C24E22 #A85D16 #2C5FAE #3A4C86 #B65B1E #5C43AE #B0432A #B98A12 #3E8A45 #B4475A #7A2B33 #B5601A "
            "#1D4796 #7B8AA8 #A92F1D #9A5418 #235A93 #2A5DB0 #24806A #8A5120 #8B4F22 #5F3413 #203354 #B0332A").split()
INK = (16, 28, 63)


def _mix_ink(h):
    rgb = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * .28 + k * .72):02X}" for c, k in zip(rgb, INK))


def _vivid(m):
    h, l, s = colorsys.rgb_to_hls(*(int(m[0][i:i + 2], 16) / 255 for i in (1, 3, 5)))
    if s > .12 and .12 < l < .97:
        s, l = min(1, s * 1.35), l * (.94 if l < .8 else .97)
    return "#" + "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(h, l, s))


def crisp(text):
    """Dark, thicker outlines and solid bright colours, so nothing looks washed out in print."""
    text = re.sub(r'stroke="(#[0-9A-Fa-f]{6})"', lambda m: f'stroke="INK{_mix_ink(m[1])[1:]}"' if m[1].upper() in OUTLINES else m[0], text)
    text = re.sub(r"#[0-9A-Fa-f]{6}", _vivid, text).replace("INK", "#")
    return re.sub(r'stroke-width="(\d+)"', lambda m: f'stroke-width="{int(m[1]) * 1.3:.1f}"' if int(m[1]) <= 14 else m[0], text)


ART = {"01": dino, "07": astronaut, "13": pizza, "22": shark, "27": detective}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for key, fn in ART.items():
        f = OUT / f"card_{key}.svg"
        f.write_text(crisp(fn()), encoding="utf-8")
        if shutil.which("rsvg-convert"):
            subprocess.run(["rsvg-convert", "-f", "pdf", str(f), "-o", str(f.with_suffix(".tmp"))], check=True)
            with pymupdf.open(f.with_suffix(".tmp"), filetype="pdf") as doc:
                doc.save(f.with_suffix(".pdf"), garbage=4, deflate=True)
            f.with_suffix(".tmp").unlink()
            subprocess.run(["rsvg-convert", "-w", "1800", str(f), "-o", str(f.with_suffix(".png"))], check=True)
        print("drew", f.name)
