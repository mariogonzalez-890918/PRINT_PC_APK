package com.jad.print;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** OS-backed session-token storage. Passwords never persist in preferences. */
final class SupportSession {
 private static final String ALIAS="printer-tab-ti-support";
 private static SecretKey key() throws Exception {
  KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
  if(!store.containsAlias(ALIAS)){KeyGenerator gen=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());gen.generateKey();}
  return (SecretKey)store.getKey(ALIAS,null);
 }
 static void save(SharedPreferences prefs,String token,String server) throws Exception {
  Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.ENCRYPT_MODE,key());cipher.updateAAD(server.getBytes("UTF-8"));
  prefs.edit().putString("support_token",Base64.encodeToString(cipher.doFinal(token.getBytes("UTF-8")),Base64.NO_WRAP)).putString("support_iv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP)).putString("support_server",server).commit();
 }
 static String load(SharedPreferences prefs,String server) throws Exception {
  if(!server.equals(prefs.getString("support_server",""))||!prefs.contains("support_token"))return "";
  Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(prefs.getString("support_iv",""),Base64.NO_WRAP)));cipher.updateAAD(server.getBytes("UTF-8"));
  return new String(cipher.doFinal(Base64.decode(prefs.getString("support_token",""),Base64.NO_WRAP)),"UTF-8");
 }
 static void clear(SharedPreferences prefs){prefs.edit().remove("support_token").remove("support_iv").remove("support_server").apply();}
}
