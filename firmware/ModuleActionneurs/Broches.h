#ifndef BROCHES_H
#define BROCHES_H

// Brochage et réglages du module actionneurs (Mega 2560 Pro, compatible Arduino Mega 2560).
// Broches réservées : 20 (SDA) et 21 (SCL), bus I2C vers le module central ; 0 et 1, USB.

#include "RadarControler.h"

// ---- Servos (3) ----
const int PinServoBarre             = 9;    // alimenté par le 5 V commun
const int PinServoTourelleAzimut    = 10;
const int PinServoTourelleElevation = 11;

// ---- Moteurs à courant continu : PWM + sens vers le module double pont en H (connecteur P2) ----
// Moteur 1 = gauche, moteur 2 = droit. Prévoir 10 kohms entre chaque PWM et la masse : moteurs
// freinés tant que le Mega n'a pas démarré.
// 6 et 7 dépendent du Timer 4 : même fréquence PWM (490 Hz) pour les deux moteurs, sans
// conflit avec les servos (Timer 5) ni avec millis()/micros() (Timer 0).
const int PinMoteurGauchePwm  = 6;          // PWM1
const int PinMoteurGaucheSens = 40;         // DIR1
const int PinMoteurDroitPwm   = 7;          // PWM2
const int PinMoteurDroitSens  = 41;         // DIR2

// ---- LED d'état (facultatives, 330 ohms en série) ----
const int PinLedPropulsionOk     = 42;
const int PinLedPropulsionErreur = 43;
const int PinLedTourelleOk       = 44;
const int PinLedTourelleErreur   = 45;

// ---- Radars : moteurs pas à pas ----
// Quatre broches sont réservées à chaque radar, quel que soit le montage :
//   RADAR_STEP_DIR : { STEP, DIR, -, - }      driver A4988, DRV8825, TMC2209...
//   RADAR_4_FILS   : { IN1, IN2, IN3, IN4 }   24BYJ48S sur carte ULN2003 (montage retenu)
// pasParTour = demi-pas (4 fils) ou micro-pas (STEP/DIR) pour UN TOUR D'ANTENNE.
//   24BYJ48S, réduction 1/32 : 64 demi-pas x 32 = 2048 par tour d'axe moteur
//   24BYJ48S, réduction 1/64 : 64 demi-pas x 64 = 4096 par tour d'axe moteur
//   Avec des engrenages : multiplier par dents roue antenne / dents pignon moteur.
//   Contrôle : 3,20,1,10,255 doit donner 10 tours en 60 s. Si l'antenne en fait 5, doubler la valeur.
// vitesseMax en tr/min d'antenne : 15 correspond à 512 demi-pas/s pour 2048.
//
// >>> À AJUSTER après mesure sur chaque radar <<<
const byte NombreRadars = 4;
const RadarParams ParamsRadars[NombreRadars] = {
	//  montage          broches              pasParTour  vitesseMax  inverser
	{ RADAR_4_FILS,   { 22, 23, 24, 25 },     2048,       15,         false },   // 1 : radar principal
	{ RADAR_4_FILS,   { 26, 27, 28, 29 },     2048,       15,         false },   // 2 : radar Thales
	{ RADAR_4_FILS,   { 30, 31, 32, 33 },     2048,       15,         false },   // 3 : mini radar 1
	{ RADAR_4_FILS,   { 34, 35, 36, 37 },     2048,       15,         false },   // 4 : mini radar 2
};
const int PinRadarsEnable = 38;             // drivers STEP/DIR seulement, non câblé avec des ULN2003

#endif
