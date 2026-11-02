package org.ps4java.legacy;
import java.lang.annotation.*;
/** Remembers only fields made mutable before definition for Forge registry injection. */
@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.FIELD)
public @interface WasFinalHolder {}
