import json
import unittest
from test_ti_inventory import TIInventoryTest
from service_bridge import key,snapshot,update

class ServiceBridgeTest(unittest.TestCase):
    setUp=TIInventoryTest.setUp
    create=TIInventoryTest.create
    asset=TIInventoryTest.asset

    def link(self,ident):
        with self.store.db() as db:db.execute('INSERT INTO ti_service_links(asset_id,local_id) VALUES(?,?)',(ident,'local-fixture'))

    def test_snapshot_and_stable_key_never_change_inventory_or_export_secrets(self):
        ident=self.create(description='Mouse',serial_number='MOUSE-1');before=self.asset(ident)
        secret=key(self.service,True);self.assertEqual(key(self.service,True),secret)
        data=snapshot(self.service);self.assertEqual(data['assets'][0]['id'],ident)
        self.assertNotIn(secret,json.dumps(data));self.assertNotIn('password',json.dumps(data));self.assertEqual(self.asset(ident),before)

    def test_updates_are_versioned_idempotent_and_only_for_linked_assets(self):
        ident=self.create(description='PC');old=self.asset(ident)
        with self.assertRaises(PermissionError):update(self.service,{'id':ident,'version':old['version'],'fields':{'area':'RH'}})
        self.link(ident);body={'id':ident,'version':old['version'],'fields':{'area':'RH','cpu':'CPU nueva'}}
        after=update(self.service,body)['asset'];self.assertEqual(after['area'],'RH');self.assertEqual(after['cpu'],'CPU nueva')
        self.assertEqual(update(self.service,body)['asset']['version'],after['version'])
        with self.assertRaises(ValueError):update(self.service,dict(body,fields={'area':'Otra área'}))
        self.assertEqual(self.asset(ident)['area'],'RH')

    def test_retirement_keeps_changes_existing_maintenance_and_identities(self):
        ident=self.create(description='PC');self.link(ident);old=self.asset(ident)
        self.store.maintain({'id':ident,'version':old['version'],'kind':'Preventivo','service_date':'2026-01-01','description':'Servicio original','provider':'Técnico','cost':'0','next_review':''},self.actor)
        old=self.asset(ident);after=update(self.service,{'id':ident,'version':old['version'],'fields':{'description':'PC sustituida','active':'0'}})['asset']
        self.assertEqual(after['state'],'Baja');self.assertEqual(after['description'],'PC sustituida');self.assertEqual(after['sku'],old['sku']);self.assertEqual(after['patrimonial_id'],old['patrimonial_id'])
        self.assertEqual(len(self.store.detail(ident)['maintenance']),1)
        with self.assertRaises(ValueError):update(self.service,{'id':ident,'version':after['version'],'fields':{'active':'1'}})

    def test_delete_is_reported_as_tombstone_and_does_not_restore_asset(self):
        ident=self.create(description='Escáner');self.link(ident)
        old=self.asset(ident)
        self.store.maintain({'id':ident,'version':old['version'],'kind':'Preventivo','service_date':'2026-01-01','description':'Mantenimiento que no debe borrarse','provider':'Técnico','cost':'0','next_review':''},self.actor)
        from ti_delete import delete
        result=delete(self.store,{'ids':[ident],'confirm':True},self.actor);self.assertEqual(result,{'deleted':0,'archived':1})
        data=snapshot(self.service);self.assertEqual(data['assets'][0]['state'],'Baja');self.assertEqual(data['deletedAssets'][0]['id'],ident)
        self.assertEqual(len(self.store.detail(ident)['maintenance']),1)
        with self.assertRaises(ValueError):update(self.service,{'id':ident,'version':1,'fields':{'description':'No recrear'}})

if __name__=='__main__':unittest.main()
