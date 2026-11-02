package org.ps4java.auth;

import java.io.*;
import java.nio.*;
import java.nio.charset.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.*;

/** Password-encrypted local refresh token. No device-derived, embedded or plaintext key. */
final class RefreshVault {
    private RefreshVault(){}
    static final int ITERATIONS=600000,MAX_FILE=65536;
    static final byte[]MAGIC={'O','R','B','V','A','U','L','T',1};
    static boolean supported(){
        try{Cipher.getInstance("AES/GCM/NoPadding");SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256");return Cipher.getMaxAllowedKeyLength("AES")>=256;}
        catch(GeneralSecurityException e){return false;}
    }
    static boolean exists(Path path)throws IOException{
        if(!Files.exists(path,LinkOption.NOFOLLOW_LINKS))return false;
        if(Files.isSymbolicLink(path)||!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)||Files.size(path)>MAX_FILE)throw new AccountSession.AuthException(AccountSession.Failure.VAULT_LOCKED);
        return true;
    }
    static byte[] key(char[]password,byte[]salt)throws GeneralSecurityException{
        PBEKeySpec spec=new PBEKeySpec(password,salt,ITERATIONS,256);
        try{return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();}
        finally{spec.clearPassword();}
    }
    static byte[]crypt(int mode,char[]password,byte[]salt,byte[]nonce,String client,byte[]data)throws GeneralSecurityException{
        byte[]key=key(password,salt);
        try{Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(mode,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,nonce));cipher.updateAAD(MAGIC);cipher.updateAAD(client.getBytes(StandardCharsets.US_ASCII));return cipher.doFinal(data);}
        finally{Arrays.fill(key,(byte)0);}
    }
    static char[]read(Path path,String client,char[]password)throws IOException{
        byte[]file=null,plain=null;
        try{
            if(!exists(path))throw new IOException();file=Files.readAllBytes(path);if(file.length<MAGIC.length+16+12+16||file.length>MAX_FILE)throw new IOException();
            for(int n=0;n<MAGIC.length;n++)if(file[n]!=MAGIC[n])throw new IOException();
            int at=MAGIC.length;byte[]salt=Arrays.copyOfRange(file,at,at+16);at+=16;byte[]nonce=Arrays.copyOfRange(file,at,at+12);at+=12;
            plain=crypt(Cipher.DECRYPT_MODE,password,salt,nonce,client,Arrays.copyOfRange(file,at,file.length));
            CharBuffer chars=StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(plain));
            char[]token=new char[chars.remaining()];chars.get(token);if(chars.hasArray())Arrays.fill(chars.array(),'\0');
            if(token.length<1||token.length>32768){Arrays.fill(token,'\0');throw new IOException();}return token;
        }catch(Exception e){throw new AccountSession.AuthException(AccountSession.Failure.VAULT_LOCKED);}
        finally{if(file!=null)Arrays.fill(file,(byte)0);if(plain!=null)Arrays.fill(plain,(byte)0);}
    }
    static void write(Path path,String client,char[]password,char[]token)throws IOException{
        byte[]plain=null,encrypted=null;Path temporary=null;
        try{
            if(password.length<12||password.length>128||token.length<1||token.length>32768)throw new IOException();
            exists(path);Path parent=path.toAbsolutePath().getParent();if(parent==null||!Files.isDirectory(parent)||Files.isSymbolicLink(parent))throw new IOException();
            byte[]salt=new byte[16],nonce=new byte[12];SecureRandom random=new SecureRandom();random.nextBytes(salt);random.nextBytes(nonce);
            ByteBuffer encoded=StandardCharsets.UTF_8.encode(CharBuffer.wrap(token));plain=new byte[encoded.remaining()];encoded.get(plain);if(encoded.hasArray())Arrays.fill(encoded.array(),(byte)0);
            encrypted=crypt(Cipher.ENCRYPT_MODE,password,salt,nonce,client,plain);
            temporary=Files.createTempFile(parent,".account-vault-",".tmp");
            try(OutputStream stream=Files.newOutputStream(temporary,StandardOpenOption.WRITE,StandardOpenOption.TRUNCATE_EXISTING)){stream.write(MAGIC);stream.write(salt);stream.write(nonce);stream.write(encrypted);}
            // A failed atomic replace is a storage error, never a plaintext fallback.
            Files.move(temporary,path,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);temporary=null;
        }catch(Exception e){throw new AccountSession.AuthException(AccountSession.Failure.VAULT_UNAVAILABLE);}
        finally{if(plain!=null)Arrays.fill(plain,(byte)0);if(encrypted!=null)Arrays.fill(encrypted,(byte)0);if(temporary!=null)try{Files.deleteIfExists(temporary);}catch(IOException ignored){}}
    }
    static void delete(Path path)throws IOException{exists(path);try{Files.deleteIfExists(path);}catch(IOException e){throw new AccountSession.AuthException(AccountSession.Failure.VAULT_UNAVAILABLE);}}
}
