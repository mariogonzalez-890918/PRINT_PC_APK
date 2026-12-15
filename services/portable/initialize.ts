import {initialize} from '../server/init.js';
import {db} from '../server/core.js';
export async function initializePortable(){try{await initialize();}finally{await db.$disconnect();}}
