import re
txt = open(r"D:\KiCad\share\kicad\symbols\Regulator_Switching.kicad_sym", encoding="utf-8").read()
for name in ["LM5175PWP"]:
    i = txt.find('\n\t(symbol "%s"' % name)
    j = i; d=0
    while True:
        c = txt[j]
        if c=='(': d+=1
        elif c==')':
            d-=1
            if d==0: break
        j+=1
    blk = txt[i:j+1]
    print(name, len(blk))
    for m in re.finditer(r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)(.*?)\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', blk, re.S):
        print("  pin", m.group(8), "=", m.group(7), "|", m.group(1), m.group(2), "at", m.group(3), m.group(4), m.group(5))
