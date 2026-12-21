
#ifndef CASSARD_PROTOCOL_H
#define CASSARD_PROTOCOL_H

//---------------------------------------------------------------------------------------------------------------------------------------
//MODULE CONSTANTS
//---------------------------------------------------------------------------------------------------------------------------------------

const byte MODULE_TOURELLE = 1;
const byte MODULE_PROPULSION = 2;
const byte MODULE_RADAR = 3;
const byte MODULE_ALIMENTATION = 4;	// traite par le central lui-meme (relais), jamais emis sur le bus I2C

//---------------------------------------------------------------------------------------------------------------------------------------
//PROTOCOL CONSTANTS
//---------------------------------------------------------------------------------------------------------------------------------------

const byte TOURELLE_SETUP 					= 1;
const byte TOURELLE_SETID 					= 2;
const byte TOURELLE_SETCHANGESPEED 			= 3;
const byte TOURELLE_SETAZIMUTELEVATION 		= 4;

const byte PAP_SETUP 						= 10;
const byte BRU_SETUP 						= 11;
const byte PROPULSION_FORWARDENGINE			= 12;
const byte PROPULSION_REVERSEENGINE			= 13;
const byte PROPULSION_STOPENGINE			= 14;
const byte PROPULSION_TURNRIGHT				= 15;
const byte PROPULSION_TURNLEFT				= 16;
const byte PROPULSION_GOSTRAIGHT			= 17;
const byte PROPULSION_SETPROPORTIONALMODE	= 18;
const byte PROPULSION_HEARTBEAT				= 19;	// emis par le central seul, refuse s'il vient de l'interface

const byte RADAR_ROTATERIGHT				= 20;
const byte RADAR_ROTATELEFT					= 21;
const byte RADAR_STOP						= 22;
const byte RADAR_COUNT						= 4;
const byte RADAR_MAXSPEED					= 60;	// tr/min

const byte ALIMENTATION_MARCHE				= 30;
const byte ALIMENTATION_ARRET				= 31;

const byte END_OF_TRAME	   					= 255;

#endif