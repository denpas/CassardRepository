#ifndef RADAR_CONTROLER_H
#define RADAR_CONTROLER_H

#include <Arduino.h>

// Rotation continue d'une antenne radar par moteur pas à pas, sans bloquer loop() :
// Update() émet au plus un pas par appel. Démarrages, arrêts et inversions suivent une
// rampe pour que le moteur ne décroche pas.

enum RadarMontage { RADAR_STEP_DIR, RADAR_4_FILS };

struct RadarParams
{
	RadarMontage montage;
	byte pins[4];
	unsigned int pasParTour;
	byte vitesseMax;		// tr/min
	bool inverser;
};

const float RadarRampeTrMinParSeconde = 20.0;	// 0 à 20 tr/min en une seconde
const unsigned long RadarRampePeriodeMs = 10;

class RadarControler
{
	public:
		void Setup(const RadarParams& params);
		void Rotate(int trMin);					// > 0 : droite, < 0 : gauche, 0 : arrêt ; borné à vitesseMax
		void Update();
		bool IsMoving() const { return _vitesse != 0 || _consigne != 0; }
	private:
		void Step();
		void WriteCoils(byte motif);
		void ApplySpeed();

		RadarParams _params;
		float _consigne = 0;					// tr/min
		float _vitesse = 0;						// tr/min, valeur courante de la rampe
		bool _avant = true;
		byte _phase = 0;
		unsigned long _intervalle = 0;			// µs entre deux pas, 0 : à l'arrêt
		unsigned long _dernierPas = 0;
		unsigned long _derniereRampe = 0;
};

inline void RadarControler::Setup(const RadarParams& params)
{
	_params = params;
	byte nombre = params.montage == RADAR_4_FILS ? 4 : 2;
	for (byte i = 0; i < nombre; i++)
	{
		digitalWrite(params.pins[i], LOW);
		pinMode(params.pins[i], OUTPUT);
	}
}

inline void RadarControler::Rotate(int trMin)
{
	int maximum = _params.vitesseMax;
	_consigne = constrain(trMin, -maximum, maximum);
}

inline void RadarControler::ApplySpeed()
{
	if (_vitesse == 0)
	{
		_intervalle = 0;
		if (_params.montage == RADAR_4_FILS)
			WriteCoils(0);						// bobines coupées : pas d'échauffement à l'arrêt
		return;
	}
	bool avant = _vitesse > 0;
	if (_intervalle == 0)
		_dernierPas = micros();
	if (_params.montage == RADAR_STEP_DIR && (avant != _avant || _intervalle == 0))
		digitalWrite(_params.pins[1], avant != _params.inverser ? HIGH : LOW);
	_avant = avant;
	_intervalle = (unsigned long)(60000000.0 / (fabs(_vitesse) * _params.pasParTour));
}

inline void RadarControler::Update()
{
	unsigned long ms = millis();
	if (_vitesse != _consigne && ms - _derniereRampe >= RadarRampePeriodeMs)
	{
		_derniereRampe = ms;
		const float increment = RadarRampeTrMinParSeconde * RadarRampePeriodeMs / 1000.0;
		float precedente = _vitesse;
		if (_vitesse < _consigne)
			_vitesse = min(_vitesse + increment, _consigne);
		else
			_vitesse = max(_vitesse - increment, _consigne);
		// Une inversion passe toujours par un arrêt franc.
		if ((precedente > 0 && _vitesse < 0) || (precedente < 0 && _vitesse > 0))
			_vitesse = 0;
		ApplySpeed();
	}

	if (_intervalle == 0)
		return;
	unsigned long us = micros();
	if (us - _dernierPas < _intervalle)
		return;
	_dernierPas += _intervalle;
	if (us - _dernierPas >= _intervalle)
		_dernierPas = us;						// retard : on ne rattrape pas par une rafale de pas
	Step();
}

inline void RadarControler::Step()
{
	if (_params.montage == RADAR_STEP_DIR)
	{
		digitalWrite(_params.pins[0], HIGH);
		delayMicroseconds(2);					// DRV8825 : 1,9 µs minimum
		digitalWrite(_params.pins[0], LOW);
		return;
	}
	static const byte DemiPas[8] = { 0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001 };
	_phase = (_phase + (_avant != _params.inverser ? 1 : 7)) & 7;
	WriteCoils(DemiPas[_phase]);
}

inline void RadarControler::WriteCoils(byte motif)
{
	for (byte i = 0; i < 4; i++)
		digitalWrite(_params.pins[i], (motif >> i) & 1);
}

#endif
