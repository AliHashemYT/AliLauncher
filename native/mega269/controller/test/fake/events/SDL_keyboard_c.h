/* AliLauncher - created and maintained by AliHashemYT. PC test stand-in: the SDL internals SDL_orbisinput.cpp calls. */
#pragma once
void SDL_AddKeyboard(SDL_KeyboardID,const char*);void SDL_RemoveKeyboard(SDL_KeyboardID);
bool SDL_SendKeyboardKey(Uint64,SDL_KeyboardID,int,SDL_Scancode,bool);void SDL_SendKeyboardText(const char*);
