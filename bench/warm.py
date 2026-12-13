"""Warm the PLE file with bounded reads. No page locking or system changes."""
import pathlib,time,mmap,sys
table=pathlib.Path(sys.argv[1])
start=time.monotonic()
with table.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
 for pos in range(0,len(data),16*1024**2):
  available=int(next(x.split()[1] for x in open('/proc/meminfo') if x.startswith('MemAvailable:')))
  if available < 8192*1024:print('Memory pressure, stopping');break
  data[pos:pos+16*1024**2:4096]
 print(pos,time.monotonic()-start)
