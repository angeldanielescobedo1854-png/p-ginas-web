from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
p='npm/node_modules/@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2'
f=TTFont(p); print([(a.axisTag,a.minValue,a.maxValue) for a in f['fvar'].axes])
f.flavor=None; f.save('fonts/ArchivoVar.ttf')
for n,w in (('Cond',62),('Norm',100),('Wide',125)):
    g=instancer.instantiateVariableFont(TTFont(p),{'wght':900,'wdth':w}); g.flavor=None; g.save(f'fonts/Archivo{n}.ttf')
