package org.ps4java.legacy;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.util.HexFormat;

/** Select Minecraft's genuine VBO chunk path once, keeping all other user settings. */
public final class LegacyRenderSettings {
    private LegacyRenderSettings() {}
    public static void prepare(Path game)throws IOException {
        Path config=game.resolve("config"),marker=config.resolve("orbiscraft-legacy-vbo-2.18.ini"),options=game.resolve("options.txt");
        if(Files.isSymbolicLink(config)||!Files.isDirectory(config,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(marker)||Files.isSymbolicLink(options))throw new IOException("Unsafe legacy render settings path");
        if(Files.exists(marker,LinkOption.NOFOLLOW_LINKS)) {
            if(!Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)||Files.size(marker)>1024)throw new IOException("Invalid legacy render settings marker");
            return; // A later explicit user change is respected.
        }
        boolean existed=Files.exists(options,LinkOption.NOFOLLOW_LINKS);
        if(existed&&(!Files.isRegularFile(options,LinkOption.NOFOLLOW_LINKS)||Files.size(options)>256*1024))throw new IOException("Invalid legacy options file");
        byte[] before=existed?Files.readAllBytes(options):new byte[0];String hash;
        try{hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(before));}catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
        String text=new String(before,StandardCharsets.UTF_8);if(!java.util.Arrays.equals(text.getBytes(StandardCharsets.UTF_8),before))throw new IOException("Legacy options is not UTF-8");
        var matcher=java.util.regex.Pattern.compile("(?m)^useVbo:[^\\r\\n]*").matcher(text);int count=0;while(matcher.find())count++;
        if(count>1)throw new IOException("Ambiguous duplicate VBO settings");
        String after=count==1?text.replaceFirst("(?m)^useVbo:[^\\r\\n]*","useVbo:true"):text+(text.isEmpty()||text.endsWith("\n")?"":"\n")+"useVbo:true\n";
        if(existed&&!after.equals(text)) {
            Path backup=config.resolve("options-before-vbo-2.18-"+hash.substring(0,16)+".txt");
            if(Files.isSymbolicLink(backup))throw new IOException("Unsafe options backup");
            if(Files.exists(backup,LinkOption.NOFOLLOW_LINKS)){if(!Files.isRegularFile(backup,LinkOption.NOFOLLOW_LINKS)||!java.util.Arrays.equals(Files.readAllBytes(backup),before))throw new IOException("Options backup differs");}
            else Files.write(backup,before,StandardOpenOption.CREATE_NEW);
        }
        if(!after.equals(text)) {
            Path staged=options.resolveSibling("options-vbo-2.18.pending");
            Files.writeString(staged,after,StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
            try{Files.move(staged,options,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(IOException failure){Files.deleteIfExists(staged);throw failure;}
        }
        Files.writeString(marker,"schema=1\noriginal-options-sha256="+hash+"\nchunk-path=vanilla-vbo\n",StandardOpenOption.CREATE_NEW);
        System.out.println("LEGACY189_RENDER original_Minecraft_VBO_chunk_path_requested original_options_backup_preserved render_distance_unchanged");
    }
}
