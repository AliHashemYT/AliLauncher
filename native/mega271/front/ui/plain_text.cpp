// AliLauncher — created and maintained by AliHashemYT.
// 2.71: the launcher service (Java) reports in technical words. This turns what it says into everyday
// words for the screen; the original text stays in the logs. Unknown text is shown as it is.
#include "ui.h"
#include <algorithm>
#include <ctype.h>
#include <string.h>

static std::string lower(std::string s){for(auto&c:s)c=(char)tolower((unsigned char)c);return s;}
static void swap_word(std::string&s,const char*from,const char*to){
 std::string f=lower(from);size_t at=0;
 for(;;){std::string l=lower(s);at=l.find(f,at);if(at==std::string::npos)return;
  const bool left=!at||!isalnum((unsigned char)s[at-1]),right=at+f.size()>=s.size()||!isalnum((unsigned char)s[at+f.size()]);
  if(!left||!right){at+=f.size();continue;}std::string with=to;if(isupper((unsigned char)s[at])&&!with.empty())with[0]=(char)toupper((unsigned char)with[0]);s.replace(at,f.size(),with);at+=with.size();}
}
std::string ali_plain(const std::string&raw){
 if(raw.empty())return raw;const std::string l=lower(raw);
 static const struct{const char*has,*say;}whole[]={
  {"restricted to 1.20.1","Mod downloads only work for Minecraft 1.20.1 games."},
  {"select a fabric instance","Mod downloads only work for Minecraft 1.20.1 games."},
  {"select a real fabric instance","Mod downloads only work for Minecraft 1.20.1 games."},
  {"matching fabric or forge instance","This game cannot use mods that way. Use Files and USB."},
  {"close the game before","Close Minecraft first, then try again."},
  {"not compatible with the selected","This mod does not work with this Minecraft version."},
  {"incompatible dependency","This mod does not work together with the mods you have. Nothing was changed."},
  {"conflicting required","This mod does not work together with the mods you have. Nothing was changed."},
  {"no compatible required","This mod needs another mod that does not exist for this version."},
  {"no fabric release","There is no version of this for Minecraft 1.20.1."},
  {"no compatible update","You already have the newest version."},
  {"repository update check complete","Done checking. Mods with an update show an Update button."},
  {"mod transaction committed","Done. Your mods are changed."},
  {"modpack installed into separate","Modpack installed. Find it in My Games."},
  {"http ","The download server did not answer. Check your internet and try again."},
  {"hash mismatch","The download was damaged. Try again."},
  {"size mismatch","The download was damaged. Try again."},
  {"incomplete download retained","The download stopped. Choose Try the last one again."},
  {"network refresh failed","No internet. Showing the saved list."},
  {"unknownhost","No internet. Check your connection and try again."},
  {"select an item to restore","Press X on something to bring it back."},
  {"select the world that will receive","Pick the world this goes into."},
  {"unsupported desktop native payload","This mod cannot be turned on here."},
  {"mod imported disabled","Added, but turned off: it needs a PC or another Minecraft version."},
  {"mod imported.","Added. Start the game to see if it works."},
  {"another installed version","This game already has another version of this mod. Open the game, Mods, and delete that one first."},
  {"disable or remove a required","Another mod needs this one. Turn that one off first."},
  {"repository results",""},
  {"https connections validated","Your internet works."},
  {"download paused","Paused. Choose Try the last one again to go on."},
  {"job cancelled","Stopped. Nothing was changed."},
  {"world dataversion","This world was made in a different Minecraft version, so it was not added."},
  {"legacy anvil","This world was made in a different Minecraft version, so it was not added."},
  {"pack format does not match","This pack is for a different Minecraft version."},
  {"512mib limit","This game is too big to back up (over 512 MB). Copy its worlds to USB instead."},
  {"size limit","This is too big for the launcher."},
  {"runtime supports minecraft","Only Fabric modpacks for Minecraft 1.20.1 work."},
  {"invalid new instance name","This name cannot be used."},
  {"cannot rename active","Use letters, numbers, spaces, dots and dashes only."},
  {"pack preparation stopped","Could not finish making the game. Check that the PS4 has free space."},
  {"files are not installed yet","This Minecraft version is still missing files. Connect to the internet and restart the launcher."},
  {"not offered by this alilauncher","This Minecraft version is not in this AliLauncher version."},
  {"no supported orbis runtime","This Minecraft version does not work on the PS4 yet."},
  {"capability is not ready","This Minecraft version is missing from this AliLauncher version."},
 };
 // A game could not be made: say which of the three reasons it was (E2BIG is the 32-game limit, see patches.py).
 if(l.find("cannot create")!=std::string::npos||l.find("clone stopped")!=std::string::npos){
  if(l.find("(code 7)")!=std::string::npos)return "You have 32 games, which is the most. Delete one first.";
  if(l.find("(code 28)")!=std::string::npos)return "The PS4 is full. Delete something first.";
  if(l.find("(code 22)")!=std::string::npos)return "Use letters, numbers, spaces, dots and dashes in the name.";
  return "The game could not be made. Try again.";
 }
 for(const auto&w:whole)if(l.find(w.has)!=std::string::npos)return w.say;
 std::string s=raw;
 {const size_t code=s.rfind(" (code ");if(code!=std::string::npos&&code&&s.back()==')'&&s[code-1]=='.')s.erase(code);} // a full sentence needs no error number
 static const char*const words[][2]={{"isolated instance","game"},{"separate instance","new game"},{"selected instance","this game"},{"instances","games"},{"instance","game"},{"profiles","games"},{"profile","game"},
  {"recoverable trash","deleted items"},{"recoverable","saved"},{"repository","online"},{"verified","checked"},{"metadata","details"},{"transaction","change"},{"mounted",""},{"Cross","X"}};
 for(const auto&w:words)swap_word(s,w[0],w[1]);
 size_t at;while((at=s.find("  "))!=std::string::npos)s.erase(at,1);while(!s.empty()&&s[0]==' ')s.erase(0,1);
 return s;
}
