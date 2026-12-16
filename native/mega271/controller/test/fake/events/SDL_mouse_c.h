/* AliLauncher - created and maintained by AliHashemYT. PC test stand-in. */
#pragma once
void SDL_AddMouse(SDL_MouseID,const char*);void SDL_RemoveMouse(SDL_MouseID);
void SDL_SendMouseMotion(Uint64,SDL_Window*,SDL_MouseID,bool,float,float);void SDL_SendMouseButton(Uint64,SDL_Window*,SDL_MouseID,Uint8,bool);
void SDL_SendMouseWheel(Uint64,SDL_Window*,SDL_MouseID,float,float,SDL_MouseWheelDirection);
