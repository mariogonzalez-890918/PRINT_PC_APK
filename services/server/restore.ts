import dotenv from 'dotenv';
dotenv.config({path:'recovery.env',override:true,quiet:true});
const {restoreBackup}=await import('./backup.js');
if(!process.argv[2])throw new Error('Uso: node dist-server/restore.js RUTA_RESPALDO.gmpbackup (servidor detenido, destino vacío)');
await restoreBackup(process.argv[2]);
