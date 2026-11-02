from pathlib import Path
HERE=Path(__file__).resolve().parent;p=HERE/'storage-v2/WorldStorageProbe.java';assert not p.exists();p.parent.mkdir()
t=(HERE/'WorldStorageProbe.java').read_text().replace('require(n>0,"positioned write makes progress");','if(n<=0)throw new IOException("positioned write made no progress");').replace('require(n>0,"scatter read makes progress");','if(n<=0)throw new IOException("scatter read made no progress");')
p.write_text(t);p=HERE/'build-world-io-java-v2.py';assert not p.exists();t=(HERE/'build-world-io-java.py').read_text().replace('minecraft-world-storage-java-v1','minecraft-world-storage-java-v2').replace("HERE/'WorldStorageProbe.java'","HERE/'storage-v2/WorldStorageProbe.java'");p.write_text(t)
