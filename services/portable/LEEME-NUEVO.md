# Grupo Mi Pan · Nueva edición portable

1. Copia **MiPan-Servicios-Portable.exe** a una carpeta del servidor.
2. Haz doble clic. No necesita instalador, PostgreSQL, Node, Python ni `config.json`.
3. Se abre el navegador. Mantén la ventana del servidor abierta.

El programa crea automáticamente **Datos-ServiciosMiPan** junto al EXE. Esa carpeta contiene la base, archivos y configuración interna. No necesitas escribir claves ni contraseñas de base de datos. El `config.json` y los datos de las versiones anteriores se conservan y no se utilizan en este inicio nuevo. Las cuentas iniciales son Mario (`sistemas@grupomipan.com`, superadministrador) y Antonio (`soporte@grupomipan.com`, técnico, cambio obligatorio de contraseña inicial); utiliza las contraseñas indicadas anteriormente.

## Acceso desde el navegador

En el servidor, se abre `http://127.0.0.1:8088`. Desde otros equipos conectados a ZeroTier, normalmente **http://10.82.173.226:8088**. En su LAN también puede usarse **http://192.178.0.220:8088**. Las direcciones se habilitan solo si pertenecen al propio servidor. La ventana muestra las URL efectivas.

Si el puerto 8088 ya está ocupado, el programa elige automáticamente el siguiente disponible, hasta 8098. Utiliza el puerto que muestre la ventana. Para detenerlo, presiona Ctrl+C. Para volver a abrirlo, haz doble clic en el mismo EXE. Para actualizar, sustituye únicamente el EXE y conserva **Datos-ServiciosMiPan**.

El logo proporcionado se usa en la aplicación y documentos. Las protecciones de sesión, roles, CSRF, CORS y firmas/PDF inmutables siguen activas.

## Respaldar y cambiar de servidor

Entra como superadministrador, abre **Respaldos**, elige una contraseña para proteger el respaldo y descarga el archivo `.gmpportable`. Incluye usuarios, contraseñas cifradas, hojas, firmas, PDF, evidencias y configuración de SMTP/Zoho.

En otro servidor: copia este EXE a una carpeta nueva y, **sin abrirlo primero**, arrastra el respaldo sobre el EXE. Escribe la contraseña del respaldo. La aplicación lo verifica, restaura y abre el navegador. La clave interna viaja dentro del respaldo cifrado; no tienes que copiarla ni configurarla. Se rechazan destinos con datos existentes.

También puedes trasladar la instalación completa: detén el servidor y copia el EXE junto con **toda** la carpeta **Datos-ServiciosMiPan**. No borres archivos internos de esa carpeta. Los clientes solo usan el navegador; no ejecutes copias de la base en carpetas compartidas o sincronizadas.

Esta edición inicia datos nuevos. No importa automáticamente las bases PostgreSQL o los archivos sueltos de las ediciones anteriores. Sus respaldos compatibles `.gmpportable` pueden restaurarse como se describe arriba. Los PDF firmados restaurados conservan sus QR originales; utiliza el mismo dominio o IP de servicio para mantener esos enlaces.

## Configuración externa opcional

SMTP se configura desde **Correos** y OAuth desde **Configuración**. Sin un proveedor SMTP válido, la aplicación registra y firma, pero no puede entregar correos.

Para acceso público por Internet, usa un proxy HTTPS y crea opcionalmente `Datos-ServiciosMiPan/servidor.json` con `https: true`, `url` HTTPS y una lista explícita `allowedOrigins`. El puerto interno puede fijarse con `port`. Este archivo es exclusivamente de red y **no contiene claves internas**. Producción mantiene HTTPS obligatorio y orígenes exactos; no expongas el puerto HTTP directamente a Internet.
