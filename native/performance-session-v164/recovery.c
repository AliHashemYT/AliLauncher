#include "../minecraft-interactive-v1/session_policy.h"
#include <stdint.h>
/* Linked only by the isolated world-diagnostic candidate. This is not gameplay policy. */
int ps4java_world_diagnostic_recovery(uint64_t now) {
    Ps4JavaSessionStats stats;ps4java_session_stats(&stats);
    /* Java requests original normal shutdown after20s in world. Allow90s for
       that sample plus saving/stop; this isolated fixture is recoverable. */
    if(stats.world_seen&&stats.world_us&&now>=stats.world_us&&now-stats.world_us>=UINT64_C(90000000))return 2;
    /* Covers the slow original demo-button callback plus180s loading and
       cooperative-stop grace even if the observer fails. */
    if(!stats.world_seen&&stats.title_us&&now>=stats.title_us&&now-stats.title_us>=UINT64_C(360000000))return 1;
    return 0;
}
