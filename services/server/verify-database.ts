import pg from 'pg';
const client=new pg.Client({connectionString:process.env.GMP_SETUP_DATABASE_URL,connectionTimeoutMillis:5000,statement_timeout:5000,application_name:'GrupoMiPan-initial-setup'});
try{await client.connect();await client.query('SELECT 1');console.log(JSON.stringify({ok:true}));}
catch(e:any){const code=typeof e.code==='string'&&/^[A-Z0-9_]{2,30}$/.test(e.code)?e.code:'CONNECTION_FAILED';console.log(JSON.stringify({ok:false,code}));process.exitCode=1;}
finally{await client.end().catch(()=>{});}
