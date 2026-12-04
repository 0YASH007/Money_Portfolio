import urllib.request,re
u="https://allindiabullion.com/gold-rate/18-carat"
r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36","Accept":"text/html"})
h=urllib.request.urlopen(r,timeout=30).read().decode("utf-8","replace")
print(len(h))
for m in re.finditer(r"(₹|Rs\.?|&#8377;)\s?[\d,]{3,}",h):
    print(h[max(0,m.start()-150):m.end()+20].replace("\n"," ")[:260]); print("---")
