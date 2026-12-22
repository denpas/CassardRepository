// Manette de jeu (API Gamepad : DualShock 4 / DualSense en Bluetooth sur l'iPhone, USB sur ordinateur).
//
// Les affectations sont gardées dans localStorage de cet appareil. La manette est une option :
// elle ne pilote rien tant qu'elle n'est pas autorisée dans l'écran « Manette ». Les écrans de
// commande l'interrogent par CassardGamepad.start(), qui ne leur donne la manette que si l'option
// est active et qu'une manette est connectée. Les écrans restent chargés (masqués) dans la coquille :
// la manette pilote donc quel que soit l'écran affiché.
var CassardGamepad = (function()
{
	var STORAGE = "cassard-manette";

	// type : "axis" (stick, valeur de -1 à 1) ou "button" (touche, ou gâchette analogique).
	var ACTIONS = [
		{ id: "throttle", type: "axis", label: "Puissance", hint: "stick vers l'avant = marche avant" },
		{ id: "rudder", type: "axis", label: "Direction", hint: "stick à droite = barre à tribord" },
		{ id: "throttleFwd", type: "button", label: "Marche avant (gâchette)", hint: "facultatif, s'ajoute au stick" },
		{ id: "throttleRev", type: "button", label: "Marche arrière (gâchette)", hint: "facultatif, s'ajoute au stick" },
		{ id: "stop", type: "button", label: "Arrêt immédiat", hint: "moteur à l'arrêt, barre au centre" },
		{ id: "reactUp", type: "button", label: "Réactivité +", hint: "un cran de plus (0 à 5)" },
		{ id: "reactDown", type: "button", label: "Réactivité −", hint: "un cran de moins" },
		{ id: "azimuth", type: "axis", label: "Tourelle : azimut", hint: "vitesse de rotation, la tourelle reste où elle est au neutre" },
		{ id: "elevation", type: "axis", label: "Tourelle : élévation", hint: "stick vers l'avant = canon plus haut" },
		{ id: "turretCenter", type: "button", label: "Tourelle : recentrer", hint: "azimut 0°, canon à l'horizontale" },
		{ id: "relay", type: "button", label: "Alimentation de puissance", hint: "démarrer / couper (tableau de bord)" }
	];

	// Affectation d'origine : DualShock 4 en mappage standard.
	function defaults()
	{
		return {
			enabled: false,
			deadzone: 0.15,
			bindings: {
				throttle: { axis: 1, invert: true },
				rudder: { axis: 0, invert: false },
				throttleFwd: null,
				throttleRev: null,
				stop: { button: 0 },          // croix
				reactUp: { button: 12 },      // haut de la croix directionnelle
				reactDown: { button: 13 },    // bas
				azimuth: { axis: 2, invert: false },
				elevation: { axis: 3, invert: true },
				turretCenter: { button: 1 },  // rond
				relay: { button: 9 }          // Options
			}
		};
	}

	function load()
	{
		var config = defaults();
		try
		{
			var saved = JSON.parse(localStorage.getItem(STORAGE));
			if(saved)
			{
				config.enabled = saved.enabled === true;
				if(typeof saved.deadzone === "number")
				{
					config.deadzone = Math.max(0, Math.min(0.5, saved.deadzone));
				}
				for(var id in config.bindings)
				{
					if(saved.bindings && id in saved.bindings)
					{
						config.bindings[id] = saved.bindings[id];
					}
				}
			}
		}
		catch(error)
		{
		}
		return config;
	}

	var config = load();

	// Les écrans restent chargés côte à côte : un réglage fait dans l'écran « Manette »
	// doit parvenir aux autres sans rechargement.
	window.addEventListener("storage", function(event)
	{
		if(event.key === STORAGE)
		{
			config = load();
		}
	});

	function save()
	{
		try
		{
			localStorage.setItem(STORAGE, JSON.stringify(config));
		}
		catch(error)
		{
		}
	}

	function pad()
	{
		var list = navigator.getGamepads ? navigator.getGamepads() : [];
		var found = null;
		for(var i = 0; i < list.length; i++)
		{
			if(list[i] && list[i].connected && (!found || (list[i].mapping === "standard" && found.mapping !== "standard")))
			{
				found = list[i];
			}
		}
		return found;
	}

	function clamp(value)
	{
		return Math.max(-1, Math.min(1, value));
	}

	// Une valeur d'axe de -1 à 1, zone morte retirée et inversion appliquée.
	function axisValue(gamepad, binding)
	{
		if(!binding || binding.axis === undefined || binding.axis >= gamepad.axes.length)
		{
			return 0;
		}
		var raw = gamepad.axes[binding.axis];
		var dead = config.deadzone;
		var magnitude = Math.abs(raw) <= dead ? 0 : (Math.abs(raw) - dead) / (1 - dead);
		return clamp((raw < 0 ? -magnitude : magnitude) * (binding.invert ? -1 : 1));
	}

	function buttonValue(gamepad, binding)
	{
		if(!binding || binding.button === undefined || binding.button >= gamepad.buttons.length)
		{
			return 0;
		}
		var button = gamepad.buttons[binding.button];
		return button.pressed ? Math.max(button.value, 0.01) : button.value > 0.05 ? button.value : 0;
	}

	function pressedValue(gamepad, binding)
	{
		return !!binding && binding.button !== undefined && binding.button < gamepad.buttons.length &&
			gamepad.buttons[binding.button].pressed;
	}

	function isActive()
	{
		try
		{
			var frame = window.frameElement;
			return !frame || frame.classList.contains("active");
		}
		catch(error)
		{
			return true;
		}
	}

	// Vue d'une manette pour un gestionnaire : valeurs résolues d'après les affectations.
	var previous = {};
	function snapshot(gamepad)
	{
		var view = {
			id: gamepad.id,
			raw: gamepad,
			value: function(id)
			{
				if(id === "throttle")
				{
					return clamp(axisValue(gamepad, config.bindings.throttle) +
						buttonValue(gamepad, config.bindings.throttleFwd) - buttonValue(gamepad, config.bindings.throttleRev));
				}
				return axisValue(gamepad, config.bindings[id]);
			},
			pressed: function(id) { return pressedValue(gamepad, config.bindings[id]); },
			// Vrai une seule fois à l'appui de la touche.
			edge: function(id) { return view.pressed(id) && !previous[id]; }
		};
		return view;
	}

	function rememberButtons(view)
	{
		ACTIONS.forEach(function(action)
		{
			if(action.type === "button")
			{
				previous[action.id] = view ? view.pressed(action.id) : false;
			}
		});
	}

	var timer = null;
	var lastTick = 0;

	// handler(vue, secondes écoulées) : vue = null quand la manette ne doit rien commander
	// (option coupée ou manette absente) ; l'écran doit alors revenir au neutre.
	function start(handler, options)
	{
		if(timer !== null)
		{
			clearInterval(timer);
		}
		lastTick = Date.now();
		timer = setInterval(function()
		{
			var now = Date.now();
			var elapsed = Math.min(0.25, (now - lastTick) / 1000);
			lastTick = now;
			var gamepad = config.enabled || (options && options.always) ? pad() : null;
			var view = gamepad ? snapshot(gamepad) : null;
			handler(view, elapsed);
			rememberButtons(view);
		}, 40);
	}

	// Attend un mouvement de stick ou l'appui d'une touche : callback({axis: n}) ou ({button: n}).
	function learn(type, callback)
	{
		var first = pad();
		var baseline = first ? Array.prototype.slice.call(first.axes) : [];
		var wasDown = first ? first.buttons.map(function(b) { return b.pressed; }) : [];
		var handle = setInterval(function()
		{
			var gamepad = pad();
			if(!gamepad)
			{
				return;
			}
			var i;
			if(type === "axis")
			{
				for(i = 0; i < gamepad.axes.length; i++)
				{
					if(Math.abs(gamepad.axes[i] - (baseline[i] || 0)) > 0.6)
					{
						clearInterval(handle);
						callback({ axis: i, invert: false });
						return;
					}
				}
			}
			else
			{
				for(i = 0; i < gamepad.buttons.length; i++)
				{
					if(gamepad.buttons[i].pressed && !wasDown[i])
					{
						clearInterval(handle);
						callback({ button: i });
						return;
					}
					wasDown[i] = gamepad.buttons[i].pressed;
				}
			}
		}, 40);
		return function() { clearInterval(handle); };
	}

	return {
		ACTIONS: ACTIONS,
		config: function() { return config; },
		save: save,
		reset: function()
		{
			var enabled = config.enabled;
			config = defaults();
			config.enabled = enabled;
			save();
			return config;
		},
		enabled: function() { return config.enabled; },
		setEnabled: function(on) { config.enabled = !!on; save(); },
		pad: pad,
		isActive: isActive,
		start: start,
		learn: learn,
		snapshot: snapshot,
		_axisValue: axisValue
	};
})();
