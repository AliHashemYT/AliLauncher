package org.ps4java.fixture;
// Windows' platform FileKey has different fields. JNI tests use this fixture;
// the target class contract is separately pinned/generated from BSD FileKey.java.
public final class FileKeyFields {
    public long st_dev;
    public long st_ino;
}
