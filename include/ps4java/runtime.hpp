// AliLauncher — created and maintained by AliHashemYT.
#pragma once
#include "ps4java/platform.hpp"

namespace ps4java {
// These describe the executing desktop. They never attest to PS4 compatibility.
Json runtime_capabilities();
// The call lasts for the lifetime of the child JVM; the caller owns the profile lock.
// Arguments/tokens remain in memory and are excluded from the returned report.
Json launch_desktop(const Json& launch_details);
}
