/* AliLauncher, created and maintained by AliHashemYT. PC tests only: an invented player with an invented token. */
package org.ps4java.auth;

public final class HostIdentity {
    public static final String TOKEN = "host-test-token-not-a-real-one";
    private HostIdentity() {}
    public static LaunchIdentity create() { return LaunchIdentity.verified("HostTest", "00000000000040008000000000000001", TOKEN, Long.MAX_VALUE, AccountSession.SYSTEM); }
}
