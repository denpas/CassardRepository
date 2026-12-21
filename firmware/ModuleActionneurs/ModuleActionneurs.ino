// Module actionneurs du Cassard — Arduino Mega 2560.
//
// Remplace les deux Nano (anciens Nano de tourelle et de propulsion) et ajoute les radars.
// Esclave I2C du module central ; la carte répond à elle seule aux trois adresses :
//   1 tourelle (azimut, élévation), 2 propulsion (deux moteurs, barre), 3 radars.
// Les trames tourelle et propulsion sont celles des Nano, inchangées.
// Brochage et réglages des radars : Broches.h.

#include <CassardControl.h>
#include <CassardControl/LogControler.h>
#include "TourelleControler.h"
#include "PropulsionCONTControler.h"
#include <CassardControl/I2CControler.h>
#include <CassardControl/Protocol.h>
#include "RadarControler.h"
#include "Broches.h"

#if !defined(__AVR_ATmega2560__)
#error "Ce sketch est prevu pour un Arduino Mega 2560 (arduino:avr:mega)"
#endif

const byte IndexModule = 0;
const byte IndexCommand = 1;

// Position de la tourelle à la mise sous tension : 90 = axe du navire (l'interface envoie 30 à 150).
const int TourelleAzimutInitial = 90;
const int TourelleElevationInitiale = 0;

// Sans battement du module central pendant ce délai (central bloqué, fil I2C coupé), moteurs
// arrêtés et barre au centre. La surveillance ne s'arme qu'au premier battement reçu : avec un
// central qui n'en émet pas, le comportement est celui des anciens Nano. Le délai couvre le
// chargement d'une page, pendant lequel le central n'émet pas.
const unsigned long BattementTimeoutMs = 2000;

TourelleControler Tourelle;
PropulsionCONTControler Propulsion;
RadarControler Radars[NombreRadars];
I2CControler I2C;
byte newCommand[I2CCommandMaxLength];

bool battementArme = false;
unsigned long dernierBattementMs = 0;

void setup()
{
	TourelleParams tourelle;
	tourelle.id = "TourelleCanon100mm";
	tourelle.okLedPin = PinLedTourelleOk;
	tourelle.errorLedPin = PinLedTourelleErreur;
	tourelle.servoAzimutPin = PinServoTourelleAzimut;
	tourelle.servoElevationPin = PinServoTourelleElevation;
	tourelle.smokePin = 0;
	tourelle.soundPin = 0;
	tourelle.azimutSpeed = MaxSpeed;
	tourelle.elevationSpeed = MaxSpeed;
	Tourelle.Setup(tourelle);
	Tourelle.GoToPos(TourelleAzimutInitial, TourelleElevationInitiale);

	PropulsionCONTParams propulsion;
	propulsion.id = "Propulsion";
	propulsion.okLedPin = PinLedPropulsionOk;
	propulsion.errorLedPin = PinLedPropulsionErreur;
	propulsion.leftEngineDirectionPin = PinMoteurGaucheSens;
	propulsion.leftEngineSpeedPin = PinMoteurGauchePwm;
	propulsion.rightEngineDirectionPin = PinMoteurDroitSens;
	propulsion.rightEngineSpeedPin = PinMoteurDroitPwm;
	propulsion.directionPin = PinServoBarre;
	propulsion.proportionalMode = 0;
	Propulsion.Setup(propulsion);

	digitalWrite(PinRadarsEnable, HIGH);		// drivers au repos
	pinMode(PinRadarsEnable, OUTPUT);
	for (byte i = 0; i < NombreRadars; i++)
		Radars[i].Setup(ParamsRadars[i]);

	// Le bus n'est ouvert qu'une fois les actionneurs prêts. Le masque TWAMR fait ignorer les
	// deux bits de poids faible de l'adresse : la carte répond aux adresses 0 à 3. Les
	// extensions doivent donc utiliser 0x08 et au-delà.
	I2C.SetId("ACTIONNEURS I2CControler");
	I2C.SetModuleNum(MODULE_TOURELLE);
	TWAMR = 0b11 << 1;
}

bool ProcessTourelle(byte commandLength)
{
	if (newCommand[IndexCommand] != TOURELLE_SETAZIMUTELEVATION || commandLength != 5)
		return false;
	Tourelle.GoToPos(newCommand[2], newCommand[3]);
	return true;
}

bool ProcessPropulsion(byte commandLength)
{
	const byte valeur = newCommand[2];
	switch (newCommand[IndexCommand])
	{
	case PROPULSION_STOPENGINE:
		if (commandLength != 3) return false;
		Propulsion.StopEngine();
		return true;
	case PROPULSION_GOSTRAIGHT:
		if (commandLength != 3) return false;
		Propulsion.GoStraight();
		return true;
	case PROPULSION_HEARTBEAT:
		if (commandLength != 3) return false;
		battementArme = true;
		dernierBattementMs = millis();
		return true;
	}

	if (commandLength != 4)
		return false;
	switch (newCommand[IndexCommand])
	{
	case PROPULSION_FORWARDENGINE:			Propulsion.ForwardEngine(valeur);			return true;
	case PROPULSION_REVERSEENGINE:			Propulsion.ReverseEngine(valeur);			return true;
	case PROPULSION_TURNRIGHT:				Propulsion.TurnRight(valeur);				return true;
	case PROPULSION_TURNLEFT:				Propulsion.TurnLeft(valeur);				return true;
	case PROPULSION_SETPROPORTIONALMODE:	Propulsion.SetProportionalMode(valeur);	return true;
	}
	return false;
}

// 3,20,radar,vitesse,255 : droite ; 3,21,radar,vitesse,255 : gauche (vitesse en tr/min)
// 3,22,radar,255 : arrêt. radar = 1 à 4, ou 0 pour tous.
bool ProcessRadar(byte commandLength)
{
	const byte commande = newCommand[IndexCommand];
	int vitesse;
	if (commande == RADAR_STOP && commandLength == 4)
		vitesse = 0;
	else if ((commande == RADAR_ROTATERIGHT || commande == RADAR_ROTATELEFT) && commandLength == 5)
		vitesse = commande == RADAR_ROTATERIGHT ? newCommand[3] : -(int)newCommand[3];
	else
		return false;

	const byte numero = newCommand[2];
	if (numero > NombreRadars)
		return false;
	for (byte i = 0; i < NombreRadars; i++)
		if (numero == 0 || numero == i + 1)
			Radars[i].Rotate(vitesse);
	return true;
}

void ProcessCommand(byte commandLength)
{
	bool valide = false;
	if (commandLength >= 3)
	{
		switch (newCommand[IndexModule])
		{
		case MODULE_TOURELLE:	valide = ProcessTourelle(commandLength);	break;
		case MODULE_PROPULSION:	valide = ProcessPropulsion(commandLength);	break;
		case MODULE_RADAR:		valide = ProcessRadar(commandLength);		break;
		}
	}
	if (valide)
		return;
	if (newCommand[IndexModule] == MODULE_TOURELLE)
		Tourelle.ErrorValueOutOfRange();
	else
		Propulsion.ErrorValueOutOfRange();
}

void CheckBattement()
{
	if (!battementArme || millis() - dernierBattementMs <= BattementTimeoutMs)
		return;
	battementArme = false;						// réarmé au prochain battement
	Propulsion.StopEngine();
	Propulsion.GoStraight();
	Propulsion.ErrorValueOutOfRange();			// signalé sur la LED d'erreur
}

void UpdateRadars()
{
	bool enMouvement = false;
	for (byte i = 0; i < NombreRadars; i++)
	{
		Radars[i].Update();
		enMouvement = enMouvement || Radars[i].IsMoving();
	}
	digitalWrite(PinRadarsEnable, enMouvement ? LOW : HIGH);
}

void loop()
{
	UpdateRadars();

	byte commandLength;
	if (I2C.NewCommandAvailable(newCommand, commandLength))
		ProcessCommand(commandLength);
	CheckBattement();

	// Les LED n'ont pas besoin de suivre chaque tour de boucle : temps rendu aux radars.
	static unsigned long dernieresLedMs = 0;
	if (millis() - dernieresLedMs >= 10)
	{
		dernieresLedMs = millis();
		Tourelle.Update();
		Propulsion.Update();
	}
}
