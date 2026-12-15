# Configuración portable y red del servidor

El mensaje anterior se producía en `portable/config.mjs` si cualquiera de estas condiciones fallaba: `version !== 1`, puerto no entero o fuera de 1024–65535, `allowedOrigins` distinto de una lista de cadenas, o `settingsKey` distinta de una clave hexadecimal de 64 caracteres. El mensaje no identificaba el campo. No se recibió el archivo del servidor remoto, por lo que no se atribuye el fallo a un campo concreto sin verlo.

La corrección completa metadatos faltantes, normaliza un puerto numérico guardado como texto, acepta JSON con BOM de Windows y da errores separados por campo sin imprimir sus valores. Antes de actualizar un archivo existente conserva su contenido exacto en `config.json.antes-de-actualizar-*`. Una clave válida siempre se conserva; una clave faltante o inválida solo se genera cuando no existe información en `data`. Si ya hay datos, se detiene y solicita recuperar la clave original, para evitar perder acceso a SMTP y OAuth cifrados. No se modifican cuentas, contraseñas ni la base PostgreSQL.

`server/local-network.ts` comparte la política entre el lector de configuración y `server/origins.ts`. Prioriza `10.82.173.226` y admite explícitamente `192.178.0.220`, únicamente si las direcciones están asignadas a interfaces locales. No se habilita todo el rango 192.178 ni se relajan CSRF y CORS. El modo de producción sigue exigiendo HTTPS y orígenes explícitos. La configuración se valida antes de abrir la base.

## Actualizar en el servidor

1. Cierra el ejecutable anterior y sustituye únicamente el EXE por `Servicios-GrupoMiPan-Corregido.exe`. Puedes renombrarlo a `Servicios-GrupoMiPan.exe`.
2. Conserva `data`, `config.json` y sus copias originales. No elimines ni inventes `settingsKey`.
3. Si fijaste una URL, cambia solo `url` a `http://10.82.173.226:8088` con `port: 8088`, o deja `url: ""` para la selección automática. En modo local, `allowedOrigins: []` permite detectar las direcciones concretas de las interfaces del propio equipo.
4. Abre el EXE en el servidor. Desde equipos con conectividad ZeroTier usa `http://10.82.173.226:8088`; desde su LAN puede usarse `http://192.178.0.220:8088`. La consola muestra los puertos y orígenes efectivos.

No se accedió al archivo de configuración remoto. La solicitud de salud a ZeroTier:8088 no obtuvo respuesta durante la comprobación; la instalación y el firewall del servidor remoto no se dan por verificados.

## Verificación realizada

- Cinco pruebas de configuración: creación/actualización, copia exacta del original, conservación de clave y datos, rechazo seguro de clave perdida y validación de campos/orígenes.
- Cinco pruebas de orígenes, incluyendo las dos interfaces del servidor simuladas y el rechazo de IP y puertos ajenos; HTTPS de producción sigue siendo obligatorio.
- Compilación TypeScript y frontend.
- Flujo con EXE real: corrección de configuración incompleta con datos existentes conservando la clave y las contraseñas; primer arranque con configuración mínima; folios concurrentes, firma única, PDF inmutable, cola, descarga cifrada, restauración en otra carpeta y persistencia.
