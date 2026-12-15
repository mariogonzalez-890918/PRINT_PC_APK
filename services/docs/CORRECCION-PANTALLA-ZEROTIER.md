# Pantalla en blanco por HTTP en ZeroTier

Se verificó externamente que el servidor `10.82.173.226:8090` aceptaba TCP y devolvía HTTP 200 en `/`, `/api/health`, JavaScript y CSS. En el navegador, la página de esa edición aparecía en blanco.

La respuesta contenía la directiva CSP `upgrade-insecure-requests`, incluida por defecto por Helmet. En una IP no loopback, el navegador intenta cargar los módulos y estilos por HTTPS aunque el servidor local sirve HTTP. El servidor HTTP no ofrece TLS en ese puerto.

Se extrajo la configuración a `server/security.ts`, que elimina exclusivamente esa directiva en el entorno local y la conserva en producción, junto con HSTS. Siguen activas CSP, `script-src 'self'`, `connect-src 'self'`, la prohibición de marcos/objetos, CORS, CSRF, sesiones y roles. `server/index.ts` usa ese middleware.

Validación: pruebas de cabeceras locales y de producción, política de orígenes, y navegador real contra una IP ZeroTier del equipo de prueba. La edición anterior mostraba una página vacía; la corregida muestra el formulario de acceso con el logotipo. El flujo del EXE en 8090 verifica también las cabeceras, cuentas, firma, PDF y respaldo/restauración. La instalación remota necesita sustituir su EXE para recibir la corrección.

## Actualizar en el servidor

1. Cierra Servicios anterior con Ctrl+C.
2. Copia **MiPan-Servicios-8090-Web.exe** junto a **Datos-ServiciosMiPan**, en la misma carpeta del servidor.
3. Abre el EXE nuevo y permite la actualización de la regla de red si Windows la solicita. No sustituyas ni borres los datos.
4. Abre `http://10.82.173.226:8090` y pulsa Ctrl+F5.

Se mantiene 8090. No se modifican los puertos 8080 o 8766 ni las cuentas o contraseñas existentes.
