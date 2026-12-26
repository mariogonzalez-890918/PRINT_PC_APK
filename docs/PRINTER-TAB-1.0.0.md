# PRINTER-TAB 1.0.0

Versión estable: impresión, inventario, Servicios y soporte remoto en el mismo proyecto.

## Instalar y actualizar

- **Servidor Windows x64:** `PRINTER-TAB-Servidor-1.0.0.exe`. Incluye el motor completo de Servicios y no ocupa 8090.
- **PC cliente Windows x64:** `PRINTER-TAB-Instalador-1.0.0.exe`.
- **PC cliente Windows 10 de 32 bits:** `PRINTER-TAB-Instalador-1.0.0-x86.exe`.
- **Android:** `PRINTER-TAB-Android-0.6.6.apk`, con la firma anterior y cola de impresión persistente.

Instala encima de la versión anterior, con el mismo usuario Windows, sin restablecer cuentas ni repetir migraciones. Conserva primero un respaldo y el instalador anterior. En el servidor hay que cerrar PRINTER-TAB antes de ejecutar su instalador; esta primera instalación hace aparecer los módulos nuevos en la consola.

Desde **Inventario → Actualizar PCs** puedes seleccionar clientes compatibles, comprobar la versión oficial y enviarles la actualización. El instalador de clientes es ligero para que las versiones anteriores con límite de 100 MB puedan descargarlo. Cada agente comprueba su arquitectura, origen oficial y SHA256; espera a que terminen sus impresiones y vuelve a abrir el programa después de instalar. Se mantiene la opción Regresar a versión anterior.

Una configuración antigua de servidor ya no bloquea por sí sola una PC: se comprueba si su servidor local está realmente activo. El servidor que está ejecutándose se conserva protegido y se actualiza con su instalador completo, durante una pausa de servicio. Una PC apagada queda pendiente hasta reconectar. Si el cliente es demasiado antiguo o no tiene capacidad de actualización, utiliza una vez el kit de actualización manual; después se administra desde la consola. XP/7 conservan sus ediciones legacy y su compatibilidad de impresión/inventario; no reciben el motor moderno de escritorio remoto.

## Entrar desde tus computadoras

Usa la misma cuenta administradora de PRINTER-TAB desde cualquier navegador que alcance el servidor por LAN o VPN. **Recordarme 30 días en este equipo de confianza** conserva la sesión mediante una cookie HttpOnly y SameSite; salir, revocar la cuenta o cambiar su contraseña invalida los accesos correspondientes. No se guarda la contraseña en el navegador ni se incluye una clave universal en los instaladores.

Los botones **Soporte remoto**, **Mantenimientos** e **Inventario de TI** están visibles al entrar en la consola. El acceso remoto se reserva a Administrador y Superadministrador; Sistemas y Auditor mantienen sus permisos anteriores.

## Soporte remoto y administración

1. Inicia el agente actualizado en la PC destino.
2. Abre Soporte remoto y guarda una vez tu contraseña actual de PRINTER-TAB. Windows la protege con DPAPI para el usuario que ejecuta el servidor; debe capturarse de nuevo si cambia o si migras a otra PC/usuario Windows.
3. Selecciona una PC y elige solo lectura o control. Se comparte el escritorio del usuario que ejecuta el agente; no necesita aceptar cada conexión. La PC conserva un indicador y el botón Detener soporte. No hay modo oculto.
4. En Administración del equipo remoto puedes consultar sus usuarios locales, reiniciar, apagar o cancelar el apagado. Reiniciar/apagar requiere confirmación, se programa en 60 segundos y puede cerrar aplicaciones: guarda los documentos antes. Se registra qué administrador solicitó la operación.
5. Para cambiar una contraseña local de Windows, selecciona la cuenta, escribe su contraseña actual y la nueva dos veces. Se usa la operación de cambio de Windows para conservar sus credenciales protegidas. Se respetan sus políticas; no se cambian cuentas de dominio ni de controladores de dominio. La autenticación de PRINTER-TAB no sustituye permisos del sistema operativo.
6. Las contraseñas de PRINTER-TAB y Servicios se administran con los enlaces de esa misma sección. Servicios conserva su recuperación de acceso, sus usuarios y su clave original; cambiar una contraseña de acceso no reemplaza `.clave-servidor`.

Las operaciones tienen identificador y comprobante persistente. Después de una interrupción no se repiten automáticamente apagados ni cambios de contraseña; se informa resultado incierto para revisar la PC. Las contraseñas de Windows viajan únicamente a su agente autorizado, se protegen con DPAPI mientras están pendientes y se retiran de la cola al entregarse. No aparecen en el historial ni en el comprobante local.

El escritorio remoto conserva límites de sesión e indicador local. Los avisos protegidos, el inicio de sesión de Windows y UAC pueden necesitar atención local o permisos adecuados. El soporte sigue identificándose como PRINTER-TAB y registra sus conexiones.

## Enviar archivos

Puedes enviar archivos de hasta **10 MB** desde la consola a una PC registrada. Se conservan en `%LOCALAPPDATA%\JADPrint\agent\support-files` bajo una carpeta por transferencia. El resultado muestra la ruta exacta. Se comprueban nombre, tamaño y SHA256; el archivo no se abre ni se ejecuta automáticamente. La copia temporal del servidor se retira al confirmar la entrega. No es acceso libre a carpetas personales ni transferencia de archivos desde la PC hacia el servidor.

## Redes, Android y alcance

Se utilizan las rutas del servidor ya configuradas: LAN, ZeroTier o Radmin. No se abre un servidor VNC ni el puerto 5900. Usa VPN o HTTPS para cifrar el tráfico; HTTP por sí solo no cifra contraseñas ni pantalla.

La APK mantiene el envío persistente independiente de la pantalla de la aplicación. Android y la VPN deben permitir trabajo en segundo plano. Las restricciones de batería, cuotas o forzar detención pueden demorar los envíos. El control nativo desde la APK y de tablets como equipos destino queda para una siguiente etapa, con los permisos que exija Android; esta versión controla PCs Windows compatibles.

Se conservan QR, inventario, impresión y hojas completas de Servicios. Los instaladores no cambian automáticamente contraseñas de cuentas existentes ni contienen credenciales de producción.

## Validación

Se prueban permisos, almacenamiento DPAPI con credenciales sintéticas, sesiones recordadas y revocación, cola de administración, ausencia de repetición tras interrupciones, transferencias sin ejecución, actualización y el visor en navegador. Las operaciones de Windows, captura e inyección se simulan en pruebas: no se apagaron equipos, no se cambiaron cuentas locales reales ni se tomaron pantallas de producción. Valida primero una sesión y una impresión en una PC/tablet de prueba, especialmente pantalla apagada y ahorro de batería de Android.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
