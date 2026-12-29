package com.jad.print;
import android.content.*;
import android.security.keystore.*;
import android.util.Base64;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.security.KeyStore;
final class VncSecrets {
 static final String ALIAS="printer-tab-vnc-device";
 static SecretKey key()throws Exception{KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);if(!store.containsAlias(ALIAS)){KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");g.init(new KeyGenParameterSpec.Builder(ALIAS,3).setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());g.generateKey();}return (SecretKey)store.getKey(ALIAS,null);}
 static String load(SharedPreferences prefs,String binding)throws Exception{if(!binding.equals(prefs.getString("vnc_binding","")))return "";Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(prefs.getString("vnc_iv",""),2)));c.updateAAD(binding.getBytes("UTF-8"));return new String(c.doFinal(Base64.decode(prefs.getString("vnc_data",""),2)),"UTF-8");}
 static void save(SharedPreferences prefs,String binding,String value)throws Exception{Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,key());c.updateAAD(binding.getBytes("UTF-8"));prefs.edit().putString("vnc_binding",binding).putString("vnc_iv",Base64.encodeToString(c.getIV(),2)).putString("vnc_data",Base64.encodeToString(c.doFinal(value.getBytes("UTF-8")),2)).commit();}
}
