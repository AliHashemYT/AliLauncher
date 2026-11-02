#pragma once
// MaxMetaspace includes class metadata. The extra admission allowance also
// covers the larger compressed-class address reservation conservatively.
inline unsigned lc_class_space_mib(bool fabric){return fabric?64:16;}
inline unsigned lc_metaspace_mib(bool fabric){return fabric?192:128;}
inline unsigned lc_metadata_allowance_mib(bool fabric){return fabric?112:0;}
