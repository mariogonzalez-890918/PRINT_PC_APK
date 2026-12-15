# Servicios por ZeroTier en TCP 8090

## Usar en el servidor

1. Cierra la ventana anterior de **Servicios** con Ctrl+C. Mantén los otros proyectos en sus puertos actuales.
2. Copia **MiPan-Servicios-8090.exe** junto a **Datos-ServiciosMiPan**, en la misma carpeta donde abrías el EXE anterior.
3. Abre el nuevo EXE. Ajusta automáticamente las opciones de red a **8090**, conserva los datos y las claves, y verifica una regla de firewall para ZeroTier. Si hace falta crearla o actualizarla, Windows solicita permiso de administrador.
4. Acepta ese permiso. La regla permite únicamente el programa del servidor, TCP 8090, en las interfaces ZeroTier y desde subredes locales de esas interfaces. El firewall sigue activo y las reglas de otros proyectos no se modifican.
5. Desde un cliente conectado a tu red ZeroTier, abre **http://10.82.173.226:8090**. En el propio servidor: **http://127.0.0.1:8090**. La aplicación muestra las direcciones reales al iniciar.

El nuevo EXE funciona aunque lo renombres. Conserva **Datos-ServiciosMiPan**. No hay que editar `config.json`, volver a crear cuentas ni cambiar contraseñas. Si 8090 ya está ocupado, se detiene con un mensaje concreto; no se elige 8080 ni 8766 como alternativa.

Si no se pudo confirmar el permiso del firewall, cierra Servicios y abre **MiPan-Servicios-8090.exe** con clic derecho → **Ejecutar como administrador**. Si no hay interfaz ZeroTier, la consola lo indica; conecta el servidor a su red ZeroTier. Las pruebas locales no sustituyen una prueba desde otro equipo.

## Pruebas realizadas

Desde el cliente real se comprobó que `10.82.173.226:8080` y `:8766` respondían HTTP 200, y que `:8088` y `:8090` no respondían antes de instalar esta edición. Esto confirma que ZeroTier y las aplicaciones anteriores eran alcanzables; el acceso al nuevo puerto se verifica después de abrir el nuevo EXE en el servidor.

Pruebas locales automatizadas:

- Migración de opciones a 8090 con copia exacta de las opciones previas; conservación de la base y la clave, e idempotencia.
- Rechazo seguro de 8090 ocupado o una instancia anterior abierta.
- Política PowerShell simulada: un único programa y TCP 8090, exclusivamente por ZeroTier; no se crearon reglas en el equipo de pruebas.
- EXE real en 8090: primer arranque y reinicio, cuentas, acceso HTTP por una dirección ZeroTier del equipo de prueba, CORS, firma, PDF, cifrado interno y respaldo/restauración con credenciales OAuth descifrables.

Construcción: `pnpm package:8090`. Verificación: `pnpm test:8090`.
