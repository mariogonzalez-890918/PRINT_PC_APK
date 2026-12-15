# Corrección del guardado de configuración inicial

## Causa raíz

La validación anterior estaba en `scripts/launcher.cjs`, en el POST del configurador:

```js
const origin = req.headers.origin;
if (origin !== `http://127.0.0.1:${server.address().port}`) {
  res.writeHead(403).end('Origen inválido');
}
```

El valor rechazado era el encabezado HTTP **Origin**, no un campo de PostgreSQL ni el campo de URL de acceso. `localhost` y `127.0.0.1` resuelven al equipo local, pero son orígenes distintos para el navegador. El configurador escucha en un puerto temporal; `APP_URL` define la URL posterior de la aplicación. Usar el puerto 3000 como origen del configurador tampoco es correcto si este escucha en otro puerto.

## Archivos modificados

- `scripts/setup-server.cjs`: extrae el manejador real del formulario para probarlo. Valida Host, conexión local, Origin (o Referer del mismo configurador cuando falta Origin), token CSRF y tamaño/tipo del formulario. Permite ambos nombres locales exclusivamente en el puerto temporal real. Rechaza origen opaco, sitios ajenos y solicitudes cross-site. Comprueba campos, disponibilidad del puerto y conexión PostgreSQL con SELECT 1 antes de guardar; conserva cualquier `.env` existente.
- `scripts/launcher.cjs`: utiliza ese manejador y ejecuta la comprobación PostgreSQL pasando la conexión por entorno, no por argumentos ni logs.
- `server/origins.ts`, `server/auth.ts`, `server/index.ts`: CORS con lista explícita y validación de origen para CSRF. Las cookies y el token CSRF siguen activos. En desarrollo permite ambos nombres locales en 3000 y en el puerto local configurado. Producción requiere HTTPS y ALLOWED_ORIGINS explícito que incluya APP_URL.
- `server/verify-database.ts`: consulta SELECT 1 y devuelve códigos de error seguros. No crea bases ni cambia usuarios.
- `server/init.ts`: el arranque normal retorna sin cambiar cuentas, contraseñas o catálogos cuando ya existen usuarios. La aplicación explícita de perfiles es una operación aparte y no debe ejecutarse para esta corrección.
- `scripts/package-windows.mjs`: integra el nuevo manejador dentro del exe y distribuye la comprobación de conexión.

Los errores distinguen origen, Host, CSRF, URL inválida, diferencia de puertos, puerto ocupado, fallo PostgreSQL y archivo existente. El registro técnico contiene códigos, orígenes públicos y puertos; nunca contraseñas, conexión completa ni token CSRF.

## Actualizar conservando datos

Detén la aplicación y actualiza el código del paquete, conservando `.env`, `recovery.env` y `data`. No ejecutes `--apply-initial-accounts`, no recrees la base `servicios` ni cambies contraseñas para corregir este error. Si ya existe `.env`, se conserva y el asistente no la sobrescribe. Si la configuración inicial no llegó a guardarse, abre el enlace temporal nuevo que muestra el exe.

En desarrollo local, usa por ejemplo:

```dotenv
NODE_ENV=development
PORT=3000
APP_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

En producción, indica tu dominio real, por ejemplo:

```dotenv
NODE_ENV=production
PORT=3000
APP_URL=https://servicios.tu-dominio.com
ALLOWED_ORIGINS=https://servicios.tu-dominio.com
```

El proxy HTTPS público puede escuchar en 443 y comunicarse con el puerto interno 3000. En desarrollo local directo, URL y puerto deben coincidir.

## Validación

Las pruebas cubren guardado desde ambos nombres locales, origen ajeno/nulo/puerto equivocado, token CSRF inválido, fallback Referer seguro, configuración existente, fallo PostgreSQL, puerto ocupado y reglas de producción HTTPS. La prueba integrada utiliza un cluster temporal aislado PostgreSQL **18.6**, una base existente de prueba `servicios` y datos previos; comprueba SELECT 1, guardado, arranque, CORS y conservación de cuentas/hashes/datos. No utiliza la conexión ni información del servidor del usuario.
