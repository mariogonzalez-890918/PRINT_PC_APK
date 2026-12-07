# Validación de PRINTER-TAB 0.3.0

- 29 pruebas automatizadas aprobadas: registro por correo/código PT3, uso único, correspondencia de correo y rol, URL central configurada por administrador, impresión de PC a PC, aislamiento por equipo, compartición global de impresoras, reintentos sin duplicar trabajos, revocación y confirmación de guardado después del commit, auditorías de Windows y Android, acceso administrativo al inventario, reporte por equipo y exportación a Excel sin fórmulas ejecutables procedentes de datos recibidos.
- APK compilada con SDK 35, mínimo Android 8, versión 0.3.0 y versionCode 3. Paquete com.jad.print y certificado SHA-256 2176325ddc84fbb0ccd613e8a8a61ec7e9d31a85c3c0c59767a9a7ddcbdf6809 conservados. Verificación de firma v2/v3 y comprobación de que el DEX incluye registro PT3 e inventario.
- EXE de Windows compilado como winexe con Python, Pillow y openpyxl incluidos. Los clientes no requieren instalar Python ni Docker.
- Consulta de componentes Windows probada en modo lectura, sin imprimir ni enviar el inventario real a servicios externos.
- Consola de auditoría verificada con datos de ejemplo de Windows y Android. Descarga real del Excel verificada: hojas Equipos y Componentes, tres equipos y cuatro filas de propiedades de componentes. Captura en dist/PRINTER-TAB-auditoria-0.3.0.jpg.
- Pruebas previas de actualización 0.1.0 a 0.2.0 conservaron la cuenta y retiraron el ejecutable anterior. La migración de esquema 0.3.0 conserva tablas y añade las de auditoría/compartición; la persistencia se verifica en pruebas temporales.

Pendiente: ejecutar la APK en dispositivos reales, probar impresión física y los caminos reales de LAN/VPN. La publicación de un servidor accesible desde datos móviles sin VPN NO está activada: requiere alojamiento o acceso público configurado. No exige comprar un dominio propio; los códigos incorporan la dirección del servicio que configure el administrador.

El proyecto incluye una plantilla opcional de alojamiento Python; no se contrató ni desplegó ningún servicio. El inventario es reportado por los agentes, con los campos que permita cada sistema. No se publican claves, contraseñas ni inventarios reales.


## Complemento Inventario de TI 0.7.0 · 4 de diciembre de 2026

- Arquitectura: Python/SQLite/HTML/JavaScript existentes; tablas aditivas ti_*, sesión administradora existente y respaldo de la base completa. Datos y protocolos de impresión/auditoría separados del registro patrimonial.
- `python -m unittest discover -s tests -v`: 91 pruebas aprobadas. Incluye 12 pruebas del módulo: catálogos, duplicados, lote atómico, concurrencia de SKU, control de versiones, movimientos/baja, mantenimiento, filtros, Excel, respaldo y autenticación de rutas.
- `python tools/test_ti_ui.py`: flujo completo en Chrome headless con servidor temporal y datos sintéticos; alta de marca/modelo y dos unidades, etiquetas con window.print simulado, edición, asignación, transferencia, mantenimiento, baja, Excel filtrado, diseño móvil y enlace desde la consola original. Sin errores JavaScript. Capturas revisadas en escritorio y móvil.
- `python tools/test_xp.py` y `python tools/test_xp.py --windows7`: protocolo nativo, inventario simulado/Excel, identidad, rutas, DPAPI y UUID aprobados contra el servidor actualizado.
- Instaladores modernos x64/x86 compilados. Archivos del módulo comparados byte a byte con los paquetes. Pruebas SQLite/catálogos/Excel ejecutadas en ambos runtimes empaquetados, sin abrir el panel ni instalar en el equipo de desarrollo.
- Pendiente: instalación de esta versión en equipos destino, impresión física de etiquetas y adaptación del formato final de etiqueta. Las pruebas no modificaron bases reales ni imprimieron documentos en impresoras de usuarios.


## Copia de auditorías y QR 0.7.1 · 4 de diciembre de 2026

- 100 pruebas Python aprobadas, incluyendo copia editable automática, migración de reportes previos, deduplicación por serie válida, rechazo de series genéricas, protección de correcciones manuales, reintento de copias fallidas, reclasificación con alias de SKU, bajas y conservación de activos al eliminar dispositivos.
- QR: acceso público solo por identificador aleatorio de 96 bits, datos de ficha limitados y escapados, sin sesión y sin ruta hacia administración. Se verifican cuatro módulos de margen, actualización de datos, tokens estables y autenticación de todos los endpoints administrativos nuevos.
- Chrome headless: flujo de inventario, auditoría recibida que crea copia editable, edición desde la auditoría y preservación tras un reporte nuevo; QR SVG renderizado leído con jsQR independiente del codificador qrcode; ficha abierta con otro navegador sin sesión y sin formularios, botones ni enlaces a la consola. Diseño móvil comprobado también en la tabla de auditorías.
- Runtimes x64/x86: copia de auditoría, SQLite, Excel, QR y ficha pública verificados en perfiles temporales. Clientes nativos XP/Windows 7 conservan sus pruebas de protocolo e inventario aprobadas.
- Las pruebas usan datos sintéticos y no imprimen físicamente. Pendiente validar instalación, controlador, material, tamaño y lectura con móviles reales. No se han probado las rutas LAN/VPN de usuarios; una URL del QR debe ser alcanzable desde ambas redes. No se modifica ninguna red ni firewall.


## Presentación QR y etiquetas 0.7.2 · 4 de diciembre de 2026

- La descripción sustituye al ID patrimonial como encabezado y la sucursal sustituye al responsable. Los campos administrativos se conservan en el inventario.
- Nueve pruebas de auditorías/QR aprobadas con validaciones ajustadas para descripción pública escapada, sucursal visible y responsable/ID patrimonial ausentes de la ficha pública.
- Flujo Chrome headless aprobado, con decodificador QR independiente y ficha móvil sin sesión: descripción y SAN PABLO visibles, sin nombres de responsables ni PAT-. La etiqueta impresa se comprueba sin impresión física.
- Instalación y resultado físico en impresora pendientes de validar en destino.


## Selección de etiquetas y responsable público 0.7.3 · 4 de diciembre de 2026

- Prueba de selección de 53 resultados filtrados en dos páginas, selección total de inventario, conjuntos vacíos y exclusión de unidades que no coinciden con los filtros. La consulta requiere administrador.
- Chrome headless: selección por página, persistencia al paginar, selección de todo el filtro e inventario, limpieza, contador y generación de 53 etiquetas mediante dos peticiones de 50 y 3, sin impresión física.
- La etiqueta mantiene descripción/sucursal sin responsable ni PAT-. La ficha abierta desde otro navegador sin sesión sí muestra el responsable, junto con descripción/sucursal, sin formulario ni acceso a la consola. Se conserva lectura independiente del QR.

- Regresión completa: 101 pruebas Python aprobadas. Ambos runtimes empaquetados verificaron selección de 53 unidades y responsable visible en ficha pública, con datos sintéticos.


## Marca/modelo desde formulario y bordes 0.8.0 · 6 de diciembre de 2026

- Chrome headless: creación de marca y modelo sin salir del alta, marca/modelo seleccionados, conservación de descripción, serie, costo y especificaciones; duplicado seleccionado sin insertarlo; cancelación y error por nombre vacío visibles en el formulario breve.
- Bordes sólidos negros comprobados en CSS de impresión y captura revisada visualmente. QR completo dentro del marco en 25×15, 30×20 y 50×25 mm, sin recortar su margen blanco. QR renderizado decodificado con lector independiente.
- Se conserva el flujo de selección por filtro/página, generación de 53 etiquetas en lotes, mantenimiento, movimientos, auditoría editable y ficha pública sin sesión con responsable. Sin impresiones físicas ni instalación en equipos de usuarios; validar salida real con el controlador y papel elegidos.

## Inventario, perfiles, importación y homologación 0.8.0 · 6 de diciembre de 2026

- Regresión completa: **120 pruebas Python aprobadas**. Después del límite adicional de columnas Excel se repitieron las tres pruebas de importación con resultado correcto.
- Perfiles: consultas permitidas para Auditor, rechazo de escritura y acceso administrativo, gestión de Sistemas sin bajas/eliminación/desactivación, actores propios en historial, revocación al cambiar perfil/contraseña, compatibilidad de sesiones del propietario y rechazo de asociaciones huérfanas. La homologación solo se programa como Administrador; Sistemas consulta el estado.
- Especificaciones: migración idempotente del ejemplo i9/LPDDR5/15.73 GB/968.54 GB, columnas numéricas y versión Office con dos puntos, conservación de correcciones manuales y notas. Excel sin proveedor/costos/garantías ni valores financieros en snapshots exportados.
- Excel de importación: plantilla generada con desplegables; validación sin guardar catálogos ni activos; confirmación por SHA256 del archivo; rechazo de duplicados, fórmulas, identificadores numéricos y archivos inválidos; lote atómico sin sobrescritura. Chrome headless descargó la plantilla, cargó un archivo sintético, validó y confirmó una unidad.
- Periféricos: EDID sintético, filtrado de impresoras virtuales, PnP separado de serie, copia repetida sin duplicar y conservación de responsable manual. Los protocolos nativos XP y Windows 7 pasaron contra servidor aislado con WMIC/Office/periféricos sintéticos; no consultaron WMI/Office reales ni imprimieron físicamente.
- Asignación rápida: varias impresoras/receptores, conservación de permisos anteriores, idempotencia y rechazo atómico de receptores inexistentes. Chrome headless completó selección de origen, impresora y receptor y guardó la autorización.
- Actualizaciones: origen fijo, arquitectura, metadatos/tamaño/SHA256, rechazo de URL y hash ajenos, separación de clientes antiguos/servidor, confirmación por versión del agente, staging con red simulada, rechazo de paquete modificado y espera de trabajos pendientes. Helper C# ejecutado exclusivamente en modo `--verify` con hash correcto e incorrecto; **no se ejecutó ningún instalador**.
- `tools/check_release.py`: igualdad de todos los archivos fuente distribuidos, cabeceras PE x86/x64, importación y plantilla en ambos runtimes empaquetados y payloads nativos x86. `tools/make_update_kit.py` reúne cuatro instaladores y APK existente con manifiestos SHA256 y comprueba integridad del ZIP.
- La UI conserva etiquetas, QR público sin sesión, búsquedas, filtros, edición, movimientos, mantenimiento, perfiles y consola original. Prueba de navegador temporal y servidor de datos ficticios; sin cambios en servicios, impresoras o cuentas reales del equipo anfitrión.
- **Pendiente en destino:** instalación/actualización real en XP SP3, Windows 7, 10 x86/x64, 11 x64 y Server 2016/2025 con Experiencia de escritorio; prueba de impresión con drivers reales y despliegue remoto entre versiones publicadas. La disponibilidad de datos periféricos depende de WMI/EDID/controladores. El cliente nativo de 32 bits se usa mediante WOW64 en Windows 7 x64. XP/7 y el servidor se actualizan manualmente; el mecanismo remoto moderno requiere primero 0.8.0, panel/agente abiertos y acceso HTTPS a GitHub.

## Eliminación de activos sin motivo · 0.8.1 · 7 de diciembre de 2026

- Regresión completa: **124 pruebas Python aprobadas**. Se repitieron las cuatro pruebas de eliminación después de añadir un mantenimiento real al escenario de dependencias; resultado correcto.
- Eliminación sin campo de motivo, confirmación obligatoria, borrado de QR/alias/eventos/mantenimientos/vínculos, registro técnico automático, conservación de activos no seleccionados y rechazo atómico si un ID no existe.
- Se conserva la auditoría original y se excluyen sus fuentes del copiado automático. Periféricos y PC eliminados no reaparecen tras nuevo reporte ni al reiniciar el servidor. Sistemas y Auditor reciben HTTP 403 en el endpoint de eliminación; solo Administrador accede.
- Chrome headless: selección de una unidad filtrada, cancelar conservando selección, confirmar eliminando la fila y deshabilitando el botón al quedar vacío. Sin formulario de motivo. Se conserva el resto del recorrido de importación, perfiles, QR, etiquetas y asignación de impresoras.
- Los paquetes modernos x86/x64 verificaron igualdad con fuentes y funcionamiento del runtime. Los protocolos nativos XP y Windows 7 pasaron con datos sintéticos. Kit ZIP y SHA256 regenerados para 0.8.1. No se eliminaron activos de usuarios ni se ejecutaron instaladores en equipos reales; la validación física por sistema operativo sigue pendiente.

## Autorización de nueva detección · 0.8.2 · 7 de diciembre de 2026

- Regresión completa: **129 pruebas Python aprobadas**. La autorización explícita vuelve a incorporar una fuente bloqueada con identidad/SKU nuevos cuando corresponde, conserva el resto de exclusiones y registra administrador/fecha. Si la PC también está bloqueada, exige autorizarla primero.
- Migración probada desde la tabla de exclusiones de tres columnas usada en 0.8.1: conserva bloqueos y recupera nombres de periféricos desde el último reporte cuando existe. Listado y autorización rechazados para Auditor y Sistemas mediante API.
- Chrome headless eliminó una detección, consultó y filtró bloqueados, canceló conservando el bloqueo y autorizó reincorporando la fila. Se conserva el resto de impresión, perfiles, importación, edición y QR. No se modificaron activos reales.

## Envío de actualización desde consola · 0.8.2 · 7 de diciembre de 2026

- Simulación HTTP completa: cliente con versión declarada 0.8.0 reporta capacidad, Administrador programa una versión estable con metadatos de publicación simulados, cliente recibe la orden por heartbeat, notifica espera por trabajo pendiente y confirma una versión nueva; la consola muestra completed.
- Se conservan comprobaciones de origen fijo, SHA256/tamaño, arquitectura, antirretroceso, esperas de trabajos, permisos y exclusión de servidor/clientes sin capacidad. La UI añade confirmación de versión/cantidad antes de Enviar actualización.
- Ambos paquetes modernos verificaron fuentes y runtime con `check_release.py`; kit y SHA256 regenerados. Protocolos nativos XP/Windows 7 con datos sintéticos, sin impresiones ni consultas WMI reales. No se ejecutaron instalaciones ni despliegues remotos en equipos de usuarios. El mecanismo requiere cliente moderno 0.8.0+, panel/agente abiertos y acceso HTTPS a GitHub; XP/7, APK y servidor mantienen actualización manual. La comprobación física por sistema operativo sigue pendiente.

## Consulta oficial y diagnóstico · 0.8.3 · 7 de diciembre de 2026

- **136 pruebas Python aprobadas**, incluidos catálogo directo sin consultar API, compatibilidad con versión antigua sin JSON, mensajes de límite de API/404/certificado/DNS/timeout, rechazo de repositorio/versión/URL/hash externos, respuestas grandes e inválidas. Solo Administrador accede a la comprobación desde consola.
- Prevalidación sin conexión externa si ninguna PC necesita actualización; se conservan motivos de omisión y la revalidación transaccional antes de crear tareas. Prueba HTTP de cliente 0.8.0 y confirmación de versión nueva conservada.
- Chrome headless comprobó botón de diagnóstico, versión enviada y mensaje recibido mediante respuesta simulada; el endpoint real se prueba por HTTP en Python con catálogo simulado. Resto del recorrido de inventario, exclusiones, permisos, QR e impresión preservado.
- Consulta real de metadatos y paquetes x64/x86 de la publicación 0.8.2 desde el entorno de desarrollo. Esto no prueba la red del servidor remoto ni determina allí la causa del mensaje original. Se añade catálogo directo para 0.8.3 y se conserva validación TLS, repositorio fijo, tamaño y SHA256, sin token incorporado ni firma digital propia.
- Fuentes y runtime de ambos paquetes, helper SHA256 y clientes nativos verificados con datos sintéticos; manifiesto JSON y kit regenerados. No se ejecutaron instalaciones en equipos reales. Clientes 0.8.0–0.8.2 conservan su consulta a API y pueden requerir instalación manual de 0.8.3 si esta no es accesible. Si se bloquea todo HTTPS hacia GitHub/CDN, se necesita corregir la conexión o usar instalación manual.

## HTTPS nativo de Windows · 0.8.4 · 7 de diciembre de 2026

- Regresión completa: **141 pruebas Python aprobadas**. Las cinco pruebas de WinHTTP se repitieron después de ampliar lectura por bloques/límites y diagnóstico con código nativo; también pasaron las siete de catálogo tras ese ajuste.
- Verificado que se abre la petición como segura, usa TLS 1.2/1.3, desactiva redirecciones automáticas para comprobar cada destino, no utiliza opciones de ignorar certificados ni envía credenciales Windows automáticamente. Rechazo simulado de certificado conserva el error; recursos se cierran en éxito, fallo y redirección rechazada.
- Pruebas reales en procesos Python x64 y x86: lectura del catálogo oficial por WinHTTP, redirecciones GitHub/CDN, fallback integrado con rechazo Python simulado mientras Windows valida la conexión real, y transferencia completa del binario oficial en memoria comprobando tamaño/SHA256. El instalador descargado no se guardó ni ejecutó. No se modificó el almacén de confianza.
- Chrome headless, fuentes y runtimes empaquetados, helper SHA256, kit y catálogo verificados. Protocolos nativos XP/Windows 7 con datos sintéticos conservados. No se ejecutaron instaladores en equipos de usuarios ni se ha probado la conexión del servidor remoto; si su Windows también rechaza la cadena, deberá corregirse el certificado/proxy autorizado. La validación permanece activa.

## QR reutilizable y etiqueta cuadrada · 0.9.0 · 7 de diciembre de 2026

- **151 pruebas Python aprobadas**. Se repitieron las siete de respaldo tras añadir limpieza de sesiones QR en restauración, con resultado correcto. Migración desde tabla QR antigua preserva tokens y suspende equipos de baja; inicialización idempotente.
- QR activo publica SKU, tipo, marca, modelo, nombre, sucursal, área y estado; conserva responsable y actualización sin serie, ID patrimonial ni datos económicos. Suspendidos/inactivos no publican datos del equipo. Eliminar un activo desprende y suspende sus etiquetas; darlas de baja conserva el vínculo suspendido.
- Credenciales Administrador/Sistemas, rechazo de Auditor/clave incorrecta, acceso limitado a una etiqueta durante 10 minutos, separación de sesión de consola, caducidad, revocación por clave/perfil y cierre de acceso. No se crean filas para visitas anónimas a enlaces desconocidos; un operador válido puede registrar una etiqueta anterior eliminada.
- Alta desde QR y vinculación en una transacción, marca/modelo nuevos, series duplicadas y revisiones obsoletas sin dejar registros huérfanos. Reactivación de un equipo dado de baja exige confirmación explícita, conserva SKU e historial y vuelve a Operativo. Eventos QR registran actor, fecha y vínculos.
- Chrome headless móvil: lectura de campos, suspensión tras eliminar/dar de baja, acceso Sistemas, reasignación a activo existente con mismo enlace, alta nueva desde formulario, Inactivo y reactivación. No se accede a la consola desde la ficha. El recorrido anterior de inventario, perfiles, importación, impresión y exclusiones se conserva.
- Etiqueta predeterminada medida en CSS a **25 × 25 mm**, borde negro de 0.2 mm y SVG sin texto. QR completo con borde y margen blanco decodificado por lector independiente a **203 y 300 dpi**; capturas revisadas. Se conserva A4/rollo y presets anteriores; etiquetas sin asignar quedan Por activar.
- Ambos paquetes verificaron igualdad con fuentes, runtimes y helper; kit y catálogo regenerados. Protocolos XP/Windows 7 pasaron con datos sintéticos. Sin impresiones físicas ni instalaciones en equipos reales: comprobar papel, adhesivo, controlador y escala al 100 % antes de etiquetar el lote completo.
