"""Stable three-letter taxonomy; existing codes are never renumbered."""
CATEGORIES = [
 ('COM','Cómputo','ESC:Computadora de escritorio|LAP:Laptop|MIN:Mini PC|AIO:All in One|WKS:Workstation|SRV:Servidor físico|THC:Thin Client|TAB:Tablet|CHR:Chromebook'),
 ('IMP','Impresoras','TIC:Impresora térmica de tickets|ETQ:Impresora térmica de etiquetas|LMO:Impresora láser monocromática|LCO:Impresora láser a color|INY:Impresora de inyección de tinta|MUL:Impresora multifuncional|MAT:Impresora matricial|POR:Impresora portátil|TTR:Impresora de transferencia térmica'),
 ('PER','Periféricos','MON:Monitor|TEC:Teclado|MOU:Mouse|WEB:Webcam|AUD:Audífonos|DIA:Diadema|BOC:Bocinas|MIC:Micrófono|ESC:Escáner de documentos|HUE:Lector de huella|TAR:Lector de tarjetas|BAR:Lector de códigos de barras|BAS:Base para laptop'),
 ('PDV','Punto de venta (PDV)','POS:Terminal POS|TAB:Tablet para POS|TIC:Impresora de tickets|CAJ:Cajón de dinero|BAR:Lector de códigos de barras|DIS:Display de cliente|BAS:Báscula electrónica|BAN:Terminal bancaria|TAC:Monitor táctil|TEC:Teclado POS'),
 ('RED','Redes y comunicaciones','ROU:Router|SAD:Switch administrable|SNA:Switch no administrable|ACP:Access Point|FIR:Firewall|MOD:Módem|ANT:Antena inalámbrica|RAC:Rack de comunicaciones|PAT:Patch Panel|TIP:Teléfono IP|TIN:Teléfono inalámbrico|REP:Repetidor Wi-Fi|CTR:Controlador de red'),
 ('ENE','Energía y protección eléctrica','UPS:UPS / No Break|REG:Regulador de voltaje|SUP:Supresor de picos|FUE:Fuente de alimentación|CAR:Cargador|PDU:PDU|BAT:Batería para UPS'),
 ('ALM','Almacenamiento y memoria','HDD:Disco duro HDD|SAT:Unidad SSD SATA|NVM:Unidad SSD NVMe|RDT:Memoria RAM DDR3|RDC:Memoria RAM DDR4|RDI:Memoria RAM DDR5|USB:Memoria USB|EXT:Disco duro externo|NAS:NAS|TSD:Tarjeta SD|MSD:MicroSD'),
 ('ACC','Accesorios y conectividad','USB:Cable USB|HDM:Cable HDMI|DPT:Cable DisplayPort|VGA:Cable VGA|ETH:Cable Ethernet|ALI:Cable de alimentación|AUS:Adaptador USB|AUC:Adaptador USB-C|AHD:Adaptador HDMI|HUB:Hub USB|DOC:Docking Station|VID:Convertidor de video|EXT:Extensión eléctrica|UTP:Bobina de cable UTP'),
 ('TEL','Telefonía y dispositivos móviles','SMA:Smartphone|CEL:Teléfono celular corporativo|FIJ:Teléfono fijo|TIP:Teléfono IP|TAB:Tablet|CAR:Cargador móvil|BAS:Base de carga|DIA:Diadema telefónica'),
 ('INF','Infraestructura y servidores','TOR:Servidor de torre|RAC:Servidor rack|BLA:Servidor blade|GAB:Gabinete de comunicaciones|RAS:Rack de servidores|ALM:Sistema de almacenamiento|KVM:KVM|RES:Unidad de respaldo|NAS:Sistema NAS|SAN:Sistema SAN'),
 ('SEG','Videovigilancia y seguridad','CIP:Cámara IP|CCT:Cámara CCTV|DVR:DVR|NVR:NVR|VID:Videoportero|ACC:Control de acceso|BIO:Lector biométrico|CER:Cerradura electrónica|MON:Monitor de vigilancia'),
 ('SOF','Software y licenciamiento','SOP:Sistema operativo|ANT:Antivirus|OFI:Licencia ofimática|ERP:Licencia ERP|DIS:Licencia de diseño|SEG:Licencia de seguridad|REM:Licencia de acceso remoto|SER:Licencia de servidor|SAS:Suscripción SaaS'),
]
KINDS = ['Activo inventariable','Accesorio','Consumible']
STATES = ['Activo','Inactivo','Operativo','En reparación','En mantenimiento','En almacén','En stock por asignarse','Baja']
CONNECTIONS = ['No aplica','USB','Ethernet','Wi-Fi','Bluetooth','Serial','Paralelo','Interno','Mixta','Otra']
BRANCHES = ['EJIDOS','SAN PABLO','EJE8','CUAUTITLAN']
