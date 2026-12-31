--!strict
-- Egg odds and rolling. No Roblox APIs, so it can be tested outside Studio.

export type Pet = {
	id: string,
	name: string,
	rarity: string,
	weight: number,
	image: string?,
}

export type Egg = {
	name: string,
	pets: { Pet },
	-- Set to true if players can pay Robux, or currency bought with Robux, to hatch.
	paidRandom: boolean?,
}

export type Odds = {
	id: string,
	name: string,
	rarity: string,
	chance: number,
	text: string,
}

local HatchCore = {}

local function isPositive(value: any): boolean
	return type(value) == "number" and value > 0 and value < math.huge
end

-- Raises a readable error if an egg is set up wrong.
function HatchCore.validateEgg(eggId: string, egg: Egg)
	assert(type(egg) == "table", `Egg "{eggId}" must be a table`)
	assert(type(egg.name) == "string", `Egg "{eggId}" needs a name`)
	assert(type(egg.pets) == "table" and #egg.pets > 0, `Egg "{eggId}" needs at least one pet`)

	local seen: { [string]: boolean } = {}
	for index, pet in egg.pets do
		assert(type(pet.id) == "string", `Egg "{eggId}" pet #{index} needs an id`)
		assert(not seen[pet.id], `Egg "{eggId}" lists pet "{pet.id}" twice`)
		assert(type(pet.name) == "string", `Pet "{pet.id}" needs a name`)
		assert(type(pet.rarity) == "string", `Pet "{pet.id}" needs a rarity`)
		assert(isPositive(pet.weight), `Pet "{pet.id}" needs a weight above 0`)
		seen[pet.id] = true
	end
end

-- Luck multiplies the weight of every pet except the most common one(s).
local function getWeights(egg: Egg, luck: number?): ({ number }, number)
	local multiplier = if luck == nil then 1 else luck
	assert(isPositive(multiplier) and multiplier >= 1, "Luck must be 1 or higher")

	local highest = 0
	for _, pet in egg.pets do
		highest = math.max(highest, pet.weight)
	end

	local weights = {}
	local total = 0
	for index, pet in egg.pets do
		local weight = if pet.weight == highest then pet.weight else pet.weight * multiplier
		weights[index] = weight
		total += weight
	end
	return weights, total
end

-- 0.25 -> "25%", 0.0005 -> "0.05%", 0.000001 -> "1 in 1,000,000"
function HatchCore.formatChance(chance: number): string
	if chance >= 0.0001 then
		local text = string.format("%.2f", chance * 100)
		text = text:gsub("0+$", ""):gsub("%.$", "")
		return text .. "%"
	end
	local digits = string.format("%.0f", 1 / chance)
	local grouped = digits:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
	return "1 in " .. grouped
end

-- The real odds for every pet in the egg, including luck.
function HatchCore.getOdds(egg: Egg, luck: number?): { Odds }
	local weights, total = getWeights(egg, luck)
	local odds: { Odds } = {}
	for index, pet in egg.pets do
		local chance = weights[index] / total
		odds[index] = {
			id = pet.id,
			name = pet.name,
			rarity = pet.rarity,
			chance = chance,
			text = HatchCore.formatChance(chance),
		}
	end
	return odds
end

-- Picks one pet. `random` must return a number from 0 up to 1.
function HatchCore.roll(egg: Egg, luck: number?, random: () -> number): Pet
	local weights, total = getWeights(egg, luck)
	local target = random() * total
	local running = 0
	for index, pet in egg.pets do
		running += weights[index]
		if target < running then
			return pet
		end
	end
	return egg.pets[#egg.pets]
end

return HatchCore
