"""Package the four compatible installers; never runs them."""
from pathlib import Path
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parents[1];DIST=ROOT/'dist';VERSION='0.9.1'
installers=['PRINTER-TAB-Instalador-'+VERSION+suffix+'.exe' for suffix in ('','-x86','-XP-x86','-Windows7-x86')]
apk='PRINTER-TAB-Android-0.6.3.apk';kit='PRINTER-TAB-Kit-Actualizacion-'+VERSION+'.zip'
readme='''PRINTER-TAB 0.9.1 - Kit de actualizacion de PCs
Aplicaciones gestionadas, desarrolladas y administradas por Area de TI GMP
sistemas@grupomipan.com

1. Extrae TODO este ZIP en una misma carpeta.
2. Cierra PRINTER-TAB. Ejecuta Actualizar-PRINTER-TAB.cmd en el equipo destino.
3. El CMD detecta Windows y abre su instalador. No necesita PowerShell.
4. Instala encima con el mismo usuario; no restablezcas ni borres sus datos.
5. Abre el cliente, inicia su agente y verifica en la consola el inventario.

XP SP3 x86: edicion XP nativa.
Windows 7 x86/x64: edicion Windows7 x86 (WOW64 en sistemas x64).
Windows 10 x86: edicion moderna -x86. x32 y x86 son 32 bits.
Windows 10/11 y Server 2016/2025 x64: edicion moderna sin sufijo.
El panel Server requiere Experiencia de escritorio. ARM64 y Vista no incluidos.

La instalacion inicial es manual. Tras instalar 0.8.0, clientes modernos pueden
recibir futuras versiones estables desde Inventario > Homologacion de PCs.
Requieren panel/agente abiertos y salida HTTPS a GitHub. XP/7 y el servidor
se actualizan manualmente con este kit; no reciben el instalador moderno.
No se han realizado instalaciones fisicas en cada sistema destino.
LAN/VPN debe llegar al servidor; el correo identifica la cuenta, no crea una ruta.

APK 0.6.3 se incluye sin cambios. No es necesario reinstalarla por estas mejoras.
Fuente e instrucciones: https://github.com/mariogonzalez-890918/PRINT_PC_APK
'''
def manifest(names):return ''.join(hashlib.sha256((DIST/name).read_bytes()).hexdigest()+'  '+name+'\n' for name in names)
catalog_name='update-manifest-'+VERSION+'.json'
catalog={'repository':'mariogonzalez-890918/PRINT_PC_APK','tag_name':'v'+VERSION,'draft':False,'prerelease':False,'assets':[]}
for name in installers:
    data=(DIST/name).read_bytes();catalog['assets'].append(dict(name=name,state='uploaded',browser_download_url='https://github.com/'+catalog['repository']+'/releases/download/v'+VERSION+'/'+name,size=len(data),digest='sha256:'+hashlib.sha256(data).hexdigest()))
(DIST/catalog_name).write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(DIST/kit,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name in installers+[apk,catalog_name]:archive.write(DIST/name,name)
    archive.write(ROOT/'tools/Actualizar-PRINTER-TAB.cmd','Actualizar-PRINTER-TAB.cmd')
    archive.writestr('LEEME.txt',readme.replace('\n','\r\n').encode('ascii'))
    archive.writestr('SHA256SUMS.txt',manifest(installers+[apk]))
(DIST/('SHA256SUMS-'+VERSION+'.txt')).write_text(manifest(installers+[apk,kit,catalog_name]),encoding='ascii')
with zipfile.ZipFile(DIST/kit) as archive:assert archive.testzip() is None
print('Kit y SHA256 listos; cuatro instaladores y APK sin cambios.')
