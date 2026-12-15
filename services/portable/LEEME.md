# Grupo Mi Pan · Servidor portable de hojas de servicio

## Abrir

1. Crea una carpeta en el servidor, por ejemplo `C:\GrupoMiPan\Servicios`.
2. Copia **Servicios-GrupoMiPan.exe** a esa carpeta y haz doble clic.
3. El navegador abre la aplicación. Mantén la ventana del servidor abierta.

No requiere instalador, Node, Python ni PostgreSQL. El motor viene dentro del EXE. La primera apertura extrae automáticamente sus componentes al perfil de Windows; puede tardar más. Si Windows solicita permiso de red, permite el acceso en tu red privada.

En el propio servidor: **http://127.0.0.1:8088**. En otros equipos y teléfonos de la red, abre la dirección que muestra la ventana, por ejemplo `http://192.168.1.20:8088`. El teléfono debe poder comunicarse con el servidor para firmar. Si el firewall bloquea conexiones, permite TCP 8088 en la red privada. No abras este puerto directamente a Internet.

Para el servidor indicado de Grupo Mi Pan, se prioriza **http://10.82.173.226:8088** por ZeroTier cuando esa dirección existe en una interfaz local. También se admite **http://192.178.0.220:8088** en su interfaz LAN. Los clientes deben tener conectividad a esa red. No se habilita todo el rango 192.178 ni orígenes ajenos: se exige la IP exacta asignada al propio servidor.

Si aparece un error de `config.json`, el mensaje identifica el campo. El EXE completa metadatos faltantes, admite el puerto numérico guardado como texto y conserva una copia `config.json.antes-de-actualizar-*` antes de actualizar. Una clave faltante o inválida solo se genera si no hay datos. Si ya existe información, conserva `data`, `config.json` y sus copias: recupera la clave original o un respaldo cifrado; no sustituyas la clave por una inventada. Para detectar la dirección automáticamente, usa `"url": ""`; para fijarla en ese servidor, usa `"url": "http://10.82.173.226:8088"`. Conserva todos los demás campos, especialmente `settingsKey`.

### Recuperar una clave interna perdida

Si el error identifica `settingsKey`, la versión actual busca primero una clave válida en copias anteriores de `config.json` y comprueba que pueda descifrar SMTP y Zoho. Si se perdió definitivamente, cierra el servidor y copia **Recuperar-GrupoMiPan.exe** junto a `config.json` y `data`; haz doble clic en ese EXE. También puedes ejecutar `Servicios-GrupoMiPan.exe --recuperar-clave`.

La recuperación guarda primero una copia consistente en `recuperacion-clave`, crea una clave aleatoria de 64 caracteres hexadecimales y conserva usuarios, contraseñas, hojas, firmas y PDF. No usa la contraseña de inicio de sesión como clave de cifrado. La configuración SMTP/OAuth cifrada con la clave perdida se archiva sin borrarla; introduce de nuevo sus credenciales en la aplicación y reintenta los correos que quedaron pausados. Si se interrumpe, vuelve a abrir el EXE para reanudar; conserva `.recuperacion-clave-pendiente.json` hasta que finalice. Guarda `recuperacion-clave` de forma privada, pues contiene copias de los datos y configuración. Después puedes seguir usando ese mismo EXE para abrir la aplicación; con una clave válida no vuelve a cambiarla.

Se conservan el logotipo proporcionado y los perfiles iniciales indicados: Mario, superadministrador (`sistemas@grupomipan.com`); Antonio, técnico (`soporte@grupomipan.com`, cambio obligatorio de contraseña inicial). Utiliza las contraseñas que ya indicaste; este manual no las incluye. Los perfiles se crean solo al estrenar una base; reiniciar no cambia contraseñas ni datos.

## Datos y actualización

`data` y `config.json` aparecen junto al EXE. `data` contiene la base SQLite, evidencias y PDF; `config.json` contiene la clave que protege la configuración SMTP y la conexión OAuth. Conserva ambos. Ejecuta una sola instancia por carpeta. La ventana muestra un error concreto si el puerto está ocupado.

El puerto predeterminado es **8088**, para evitar conflicto con el generador de SKU en 8080. Para otro puerto, cierra el servidor, modifica `port` en `config.json` y vuelve a abrirlo. La URL para QR y enlaces se detecta de la red. Si usas varias interfaces o VPN, indica en `url` la IP local de este servidor con el mismo puerto (ejemplo `http://26.1.2.3:8088` en Radmin); esa IP debe existir en una interfaz del servidor. Se admiten LAN privadas y las interfaces Radmin/CGNAT de VPN, con orígenes específicos y CSRF.

Para actualizar: descarga antes un respaldo, detén el servidor y sustituye únicamente el EXE. Conserva `data` y `config.json`. Guarda estos archivos en un disco local del servidor; evita carpetas sincronizadas y recursos compartidos de red mientras está en ejecución. Los clientes usan el navegador, no copias independientes del EXE.

## Respaldar y cambiar de servidor

1. Entra como superadministrador, abre **Respaldos**, elige una contraseña de al menos 12 caracteres y descarga el archivo `.gmpportable`.
2. Guarda el archivo y su contraseña por separado. Incluye usuarios, hojas, evidencias, firmas, PDF y configuración cifrada de correo/Zoho. No necesitas instalar una base ni copiar claves de entorno.
3. En el nuevo servidor, copia el EXE a una **carpeta nueva, sin `data`**. Sin abrirlo primero, arrastra el respaldo sobre el EXE y escribe la contraseña.
4. El programa verifica y restaura el respaldo, cierra las sesiones anteriores y abre la aplicación. Se conservan las cuentas y contraseñas; la dirección de acceso se detecta para el nuevo equipo.

Si ya abriste el EXE en el destino, usa otra carpeta nueva. La restauración rechaza datos existentes. Sin la contraseña no se puede recuperar un respaldo cifrado. También puedes restaurar desde una consola: `Servicios-GrupoMiPan.exe "C:\Respaldos\archivo.gmpportable"`.

Los respaldos de la edición PostgreSQL `.gmpbackup` tienen un formato diferente. Esta edición crea una base nueva integrada y **no importa, cambia ni elimina la base PostgreSQL existente**. Para recuperar aquellos respaldos usa su edición original. Conserva el servidor anterior si contiene información pendiente de trasladar.

Los QR y enlaces impresos en PDF ya firmados conservan su dirección original, porque esos documentos son inmutables. Para que sigan funcionando al cambiar de equipo, conserva la misma IP de servicio o el mismo dominio. Las solicitudes nuevas usan la dirección del nuevo servidor.

## Acceso público y correo

Para Internet utiliza un proxy HTTPS y configura `https: true`, `url: "https://servicios.tudominio.com"` y `allowedOrigins: ["https://servicios.tudominio.com"]` en `config.json`. HTTPS exige una lista explícita; no se permiten comodines ni HTTP en ese modo. El proxy debe ser el único acceso al puerto interno; restringe ese puerto mediante el firewall. Si el proxy está en este mismo servidor, usa 127.0.0.1:8088 como destino.

Configura el proveedor SMTP en **Correos** para el envío automático a los destinatarios institucionales. El sistema conserva una cola por destinatario; no envía mensajes sin un proveedor SMTP válido. Zoho requiere sus credenciales OAuth. No se incluyen servicios externos ni certificados TLS dentro del EXE.

## Cerrar

Presiona **Ctrl+C** en la ventana del servidor antes de apagar o mover el equipo. Para una copia manual completa, detén el servidor y copia el EXE, `config.json` y toda la carpeta `data`.
