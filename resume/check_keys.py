"""Independent checks of answer keys. Run manually from any directory."""
import csv
import hashlib
import ipaddress
import itertools as it
import math
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / "pugalo-100.csv"
with source.open(encoding="utf8", newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({r["task"] for r in rows}) == 100
assert [r["id"] for r in rows] == [f"P{i:03d}" for i in range(1, 101)]
assert set(Counter(r["subject"] for r in rows).values()) == {25}
assert Counter(r["language"] for r in rows) == {"ru":50, "kk":50}
assert sum(r["is_correct"] == "true" for r in rows) == 20
assert all((r["student_answer"] == r["correct_answer"]) == (r["is_correct"] == "true") for r in rows)
dice = [(a,b) for a,b in it.product(range(1,7), repeat=2) if a*b % 2 == 0]
balls = "RRRRBBBGG"
orders = list(it.permutations("ABCD"))
cache = []
misses = 0
for item in "ABCADBAC":
    if item in cache:
        cache.remove(item)
    else:
        misses += 1
        if len(cache) == 3:
            cache.pop(0)
    cache.append(item)
x = 250
for _ in range(5):
    x = (3*x+7) % 256
sequence = [1,2,1,3,2]
expected = [
    F(sum((a+b)%2 for a,b in dice),len(dice)), F(1,1)/(1+F(1,2)), 2*(F(1,2)-F(1,4)), 4**2*2,
    sum(0<n*n-4<8 for n in range(-9,10)), F(1,2), "(2;+∞)",
    sum(int("".join(p))%6==0 for p in it.permutations("123456",4)),
    F(2*math.comb(6,2),math.comb(8,3)), sum(4*2**n-3 for n in range(6)), -2*2,
    F(6*8,6+8+10), 12*(1-F(1,2)), 1-F(1,4), F(math.comb(5,2),31),
    math.factorial(5)-2*math.factorial(4), F(9,4), 3, sum(t*t-t for t in (2,-3)),
    F(sum(len(set(p))==2 for p in it.combinations(balls,3)),math.comb(9,3)),
    next(n for n in range(1,40) if math.factorial(n)%10**6==0), abs(3*2+4*(-3)-4)/5,
    sum(a+b+c==12 for a,b,c in it.product(range(2,6),range(1,13),range(13))),
    F(9*8*3,1*8*7+9*2*7+9*8*3), len({p for p in it.permutations("AABBC") if p[0]!=p[-1]}),
    64*(.6-.25*.8)/(.6+.25*.8), (.5*(3*144+6*9)-.5*9*6**2), round(100*math.sqrt(6*2**2/300),1),
    6**2/6, (100/300+300/450)*360/2, 5/(2-1.5), round((.3*4200*60-.2*330000)/(.5*4200),1),
    2*10*1.8/1.5, 600*340/320, 10+(30-10-4)/4, (2**-1)/(2**-3), F(600-500,900-500),
    50*2*.3*.02/.1, 415.5/(8.31*100), 2*4/(2+4)*12*(1/4+1/4), 10*math.sqrt(4),
    4.4-2*1.2, (100*2+300)/4, 9*2/(2+4), 2*(math.ceil(2/.5)-1)+1, math.sqrt(9)/2, F(2,3),
    48/(24/6+24/4), (6-2)*(300-100)/2, 340/(2*(850-510)),
    20*(160-40)/160, (10+25*160/250)/125*100, F(2*4,14), F(1,100)**2/F(9,100),
    (.04*.25-.06*.10)/.10, (25-6.6/44/.75*100)/25*100, round(5+math.log10(.1/.3),2),
    .4/4, 320-200-(200-20)*.2, 12*3/2, .30-(.44-.30), .1*2*.8*143.5, F(1,3),
    (.2*.02-.1*.01)/.3, round(10*100/125*250/300,2), .12/3, 9/(.186/1.86*.5),
    2*.8*(1-.75), F(14-4,44-4)*F(44,14), (2/(.5*1))/(4/(1*2)),
    (6-(8.8/44)*12-(3.6/18)*2)/16/(6/60), F(3,4)**4, 2*(4e-12/4)**(1/3)*1e6,
    100*12/100, F(1-F(1,4),1-F(1,2)),
    sum((n & -n).bit_length()-1 for n in range(1,17)), [2+6,2+2+4,5+4].count(8),
    (int("F80",16)-4096)%65536, sum((not a or b) and (not b or c) and a and not c for a,b,c in it.product((0,1),repeat=3)),
    3+math.ceil((40+20*2+10*3+5*3)/8),str(ipaddress.ip_network("192.168.10.77/27",strict=False).broadcast_address-1),
    len([11,5,2,1]),max(3+5,6)+5+2,sum((n%4==0 or n%6==0) and n%9!=0 for n in range(1,121)),misses,
    math.ceil(5*12/32)*4*7,sum(a>b for a,b in it.combinations([3,1,2,1],2)),
    sum((n^(n>>1)).bit_count()==2 for n in range(8)),x,3,
    sum(p.index("A")<p.index("C") and p.index("B")<min(p.index("C"),p.index("D")) for p in orders),
    sum(math.ceil(n/64)*64-n for n in (65,127,1)),
    sum(len(set(sequence[i:j]))==2 for i in range(5) for j in range(i+1,6)),
    sum((n^((n+1)%16)).bit_count() for n in range(16)),len({v for v in [None,0,0,1,None] if v is None or v!=1}),
    (2500+3*40)*8/8000,1+2*5,4+2+(2+4)-1, (4-1)*2,F(3**5-2**5,4**5)
]
assert len(expected)==len(rows)
for r, value in zip(rows,expected):
    key=r["correct_answer"].replace("−","-")
    if isinstance(value,str):
        assert key==value,(r["id"], key,value)
    else:
        assert math.isclose(float(F(key)),float(value),rel_tol=1e-9,abs_tol=1e-9),(r["id"], key,value)
print("100 keys checked. SHA-256:",hashlib.sha256(source.read_bytes()).hexdigest())
