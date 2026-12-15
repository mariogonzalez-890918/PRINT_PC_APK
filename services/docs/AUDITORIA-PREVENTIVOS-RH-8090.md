# Auditoría de mantenimientos preventivos para RH

## Actualización del servidor

Descarga un respaldo desde la aplicación. Cierra el EXE anterior y copia
`MiPan-Servicios-8090-Auditoria-RH.exe` junto a `Datos-ServiciosMiPan` en el
servidor. Conserva esa carpeta completa y abre únicamente el nuevo EXE.
El puerto continúa siendo 8090. No requiere reinstalar, editar claves,
recrear bases ni cambiar las contraseñas actuales.

## Acceso

Usa una cuenta con rol **Supervisor / Auditor** para RH. El administrador
puede crearla desde Usuarios. El perfil Auditor puede registrar revisiones
y continuarlas; el administrador puede consultar el tablero y los registros.
Los técnicos no pueden registrar auditorías RH. Se mantiene la validación
de hojas firmadas que ya existía y el historial del sistema.

## Cómo realizar una revisión

1. Abre **Auditoría → Mantenimientos preventivos**.
2. Selecciona un equipo del inventario existente. La sucursal, el área,
   el nombre y el tipo se cargan de su ficha. No se crea otro inventario.
3. El checklist se elige por el tipo registrado. Si el tipo no permite
   reconocerlo, se intenta con el nombre del equipo. Hay preguntas para
   PC, laptop, impresora térmica, impresora láser, tablet, servidor, DVR,
   PDV, maquinaria de producción y equipo de pastelería.
4. Cuando hay hojas preventivas vinculadas a ese equipo, puedes elegir
   la correspondiente y consultar sus datos y evidencias. Si no hay una
   hoja vinculada, se indica expresamente y la revisión queda relacionada
   con el equipo del inventario.
5. Responde **OK**, **NO OK**, **N/A** o **No se pudo verificar**.
   Las preguntas solo piden observar el equipo o realizar una prueba de
   uso habitual con la persona autorizada, sin diagnósticos técnicos.
6. Adjunta hasta cinco fotografías y escribe las observaciones. Puedes
   usar la cámara o la galería. Máximo 6 MB y 16 megapíxeles por foto.
   El servidor normaliza las imágenes y elimina metadatos de la foto.
7. Pulsa **Guardar auditoría**. La persona y la fecha se toman de la sesión
   y del servidor. El resultado siempre se calcula en el servidor.

No se deben incluir contraseñas, datos personales ni grabaciones de cámaras
en las fotos. Para maquinaria, las demostraciones las hace el operador
autorizado; RH no retira protecciones ni opera el equipo por su cuenta.

## Resultado

- **NO APROBADO:** hay al menos un NO OK, aunque falten otras respuestas.
- **PENDIENTE:** no hay NO OK, pero faltan respuestas, hay puntos que no se
  pudieron verificar o no se reconoció el tipo del equipo.
- **APROBADO:** todos los puntos aplicables tienen OK. Los N/A no restan.
  Una revisión con todos los puntos en N/A queda pendiente, pues no hay
  criterios aplicables que permitan aprobarla.

Las revisiones pendientes pueden ser continuadas por quien las registró.
Cada continuación crea una versión nueva y conserva la anterior. Una
revisión aprobada o no aprobada no se sobreescribe: inicia una auditoría
nueva cuando corresponda. Un cambio posterior del nombre o tipo en el
inventario no altera una revisión guardada.

## Tablero

Incluye equipos auditados, aprobados, no aprobados, pendientes, porcentaje
de cumplimiento, resultados por sucursal y por tipo. Permite filtrar por
sucursal, tipo y fechas. El filtro de resultado se aplica a la lista.

Se cuenta la última revisión de cada equipo dentro del periodo elegido.
**Cumplimiento = equipos aprobados / equipos auditados × 100**. Los pendientes
están incluidos en el total. Los equipos sin revisión guardada aún no
forman parte del tablero. Las revisiones anteriores se conservan.

## Estructura y conservación de datos

Se reutilizan Asset y sus sucursales, las cuentas AUDITOR, los componentes
de la aplicación y AuditLog, que ya es inmutable. Cada registro guarda
una copia del nombre, tipo, sucursal, preguntas, respuestas, observaciones,
auditor, resultado y referencias con hash de las fotos. AppSetting guarda
solo el puntero a la versión vigente para impedir ediciones simultáneas.

No se cambia el esquema de las bases existentes, no se modifica el
inventario y no se reescriben las hojas ni los PDF firmados. Fotografías,
registros y versiones se incluyen en los respaldos completos existentes.

## Verificación

Pruebas automatizadas de los diez checklists, estados y N/A; selección de
equipo; rechazo de respuestas de otro checklist; permisos y CSRF; fotos
válidas e inválidas; resultado calculado por servidor; reenvío idempotente;
continuación e historial; conteos por equipo, sucursal y tipo; y respaldo
con restauración de auditorías y fotos. Prueba visual con cuenta y datos
temporales de RH, sin escribir en el servidor del usuario.
