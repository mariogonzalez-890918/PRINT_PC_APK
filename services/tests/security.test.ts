import test from 'node:test';
import assert from 'node:assert/strict';
import express from 'express';
import request from 'supertest';
import {securityHeaders} from '../server/security.js';

test('LAN/ZeroTier HTTP carga JS/CSS sin forzar TLS y conserva CSP y cabeceras protectoras',async()=>{
 const app=express();app.use(securityHeaders({NODE_ENV:'local-server'}));app.get('/',(_req,res)=>res.send('<script type="module" src="/assets/app.js"></script>'));
 const r=await request(app).get('/').set('Host','10.82.173.226:8090');assert.equal(r.status,200);const csp=r.headers['content-security-policy'];assert.doesNotMatch(csp,/upgrade-insecure-requests/);for(const value of ["default-src 'self'","script-src 'self'","connect-src 'self'","frame-ancestors 'none'","object-src 'none'"])assert.ok(csp.includes(value));assert.equal(r.headers['x-content-type-options'],'nosniff');assert.equal(r.headers['strict-transport-security'],undefined);assert.equal(r.headers['referrer-policy'],'no-referrer');
});
test('producción mantiene upgrade HTTPS, HSTS y CSP',async()=>{
 const app=express();app.use(securityHeaders({NODE_ENV:'production'}));app.get('/',(_req,res)=>res.send('ok'));const r=await request(app).get('/');assert.match(r.headers['content-security-policy'],/upgrade-insecure-requests/);assert.match(r.headers['strict-transport-security'],/max-age=/);assert.equal(r.headers['x-content-type-options'],'nosniff');assert.match(r.headers['content-security-policy'],/frame-ancestors 'none'/);
});
