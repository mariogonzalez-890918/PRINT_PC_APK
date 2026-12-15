# Recuperación de settingsKey

La solicitud se refiere a la clave interna de `config.json`, no a restablecer usuarios. No se cambia ninguna contraseña, perfil ni permiso.

## Ejecutar en el servidor

1. Cierra el servidor anterior.
2. Copia **Recuperar-GrupoMiPan.exe** junto a los archivos actuales `config.json` y la carpeta `data`.
3. Abre **Recuperar-GrupoMiPan.exe**. No borres ni sustituyas esos archivos de datos.
4. La aplicación intenta recuperar una clave válida de copias anteriores. Si no existe, guarda una copia consistente y genera una clave criptográfica aleatoria. Después inicia el servidor normalmente.
5. Entra con tus cuentas y contraseñas actuales. Puedes seguir abriendo ese mismo EXE; una clave válida se conserva.

Si la clave anterior no se encuentra, hay que volver a escribir las credenciales SMTP y OAuth de Zoho que se habían cifrado con ella. Su contenido original se archiva, junto con la base y los archivos anteriores, en `recuperacion-clave`. Los correos pendientes con SMTP previamente configurado se pausan como ERROR para que el administrador revise y reintente después de configurar el proveedor; no se descartan los documentos ni la cola.

La contraseña de acceso no se utiliza como clave de cifrado. La clave hexadecimal se guarda automáticamente; no necesitas escribirla ni enviarla.

## Implementación

- `portable/recover-settings.mjs`: verificación de base, comprobación de candidatos contra SMTP/OAuth cifrados, snapshot SQLite mediante `node:sqlite.backup`, copia de evidencias/PDF, diario de recuperación y transacción idempotente. Archiva los valores cifrados en lugar de eliminarlos; registra auditoría sin secretos. Nunca escribe en User.
- `portable/config.mjs`: recupera copias verificadas; una nueva clave con datos existentes requiere el modo explícito de recuperación. Reanuda un diario pendiente y conserva el archivo original antes de escribir la clave.
- `portable/launcher.cjs`: activa recuperación con el nombre `Recuperar-GrupoMiPan.exe` o el parámetro `--recuperar-clave`.
- `server/admin.ts`: aviso para revisar SMTP y Zoho después de la recuperación.

Si ocurre una interrupción, conserva `.recuperacion-clave-pendiente.json`, `recuperacion-clave`, `data` y `config.json`; el siguiente arranque reanuda el proceso. La copia se obtiene antes de archivar las credenciales activas. Conserva las copias en un lugar privado.

## Verificación

Pruebas de recuperación de clave original, generación autorizada con datos, conservación de hashes de contraseñas y archivos, archivo de ciphertext, reanudación sin duplicar auditoría, metadatos y política de orígenes. El flujo del EXE también verifica inicio con clave perdida, lectura de configuración, nueva configuración SMTP/OAuth y que reiniciar no vuelva a generar una clave.
