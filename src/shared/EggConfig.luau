--!strict
-- Your eggs. Weights are relative: a weight of 50 is ten times as likely as 5.
-- They don't need to add up to 100.

local HatchCore = require(script.Parent.HatchCore)

local eggs: { [string]: HatchCore.Egg } = {
	Starter = {
		name = "Starter Egg",
		pets = {
			{ id = "pebble", name = "Pebble", rarity = "Common", weight = 60 },
			{ id = "mossback", name = "Mossback", rarity = "Uncommon", weight = 28 },
			{ id = "emberling", name = "Emberling", rarity = "Rare", weight = 10 },
			{ id = "stormwing", name = "Stormwing", rarity = "Legendary", weight = 1.9 },
			{ id = "voidling", name = "Voidling", rarity = "Secret", weight = 0.1 },
		},
	},
}

return eggs
