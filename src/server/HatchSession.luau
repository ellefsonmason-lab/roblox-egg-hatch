--!strict
-- Decides whether a hatch is allowed and what it gives. HatchService connects
-- this to Roblox; keeping it separate lets the rules be tested outside Studio.

export type Options = {
	eggs: { [string]: any },
	-- Check the price AND take the payment. Return false plus a reason to refuse.
	charge: (player: any, eggId: string, amount: number) -> (boolean, string?),
	-- Save the pets to the player's inventory.
	grant: (player: any, eggId: string, pets: { any }) -> (),
	-- Called if `grant` errors, so the player gets their payment back.
	refund: ((player: any, eggId: string, amount: number) -> ())?,
	getLuck: ((player: any) -> number)?,
	-- Return false if this player may not use paid random items.
	allowPaidRandom: ((player: any) -> boolean)?,
	cooldown: number?,
	maxAmount: number?,
	random: () -> number,
	clock: () -> number,
	-- Told about errors in your own functions.
	report: (message: string) -> (),
}

export type Result = {
	ok: boolean,
	reason: string?,
	eggId: string?,
	pets: { any }?,
}

local HatchSession = {}
HatchSession.__index = HatchSession

local function refuse(reason: string): Result
	return { ok = false, reason = reason }
end

function HatchSession.new(core: any, options: Options)
	for eggId, egg in options.eggs do
		core.validateEgg(eggId, egg)
	end
	return setmetatable({
		core = core,
		options = options,
		-- Weak keys, so players who left can be cleaned up.
		busy = setmetatable({}, { __mode = "k" }) :: any,
		readyAt = setmetatable({}, { __mode = "k" }) :: any,
	}, HatchSession)
end

function HatchSession.getLuck(self: any, player: any): number
	local options: Options = self.options
	local getLuck = options.getLuck
	return if getLuck then getLuck(player) else 1
end

function HatchSession.getOdds(self: any, player: any, eggId: any): { any }?
	local egg = if type(eggId) == "string" then self.options.eggs[eggId] else nil
	if not egg then
		return nil
	end
	return self.core.getOdds(egg, self:getLuck(player))
end

local function hatch(self: any, player: any, eggId: string, egg: any, amount: number): Result
	local options: Options = self.options
	if egg.paidRandom and not (options.allowPaidRandom and options.allowPaidRandom(player)) then
		return refuse("This egg isn't available for your account")
	end

	-- Roll before charging, so a setup error can't cost the player anything.
	local luck = self:getLuck(player)
	local oddsById = {}
	for _, odds in self.core.getOdds(egg, luck) do
		oddsById[odds.id] = odds.text
	end
	local pets = {}
	for index = 1, amount do
		local pet = self.core.roll(egg, luck, options.random)
		pets[index] = {
			id = pet.id,
			name = pet.name,
			rarity = pet.rarity,
			image = pet.image,
			chanceText = oddsById[pet.id],
		}
	end

	local paid, reason = options.charge(player, eggId, amount)
	if not paid then
		return refuse(reason or "You can't hatch this egg yet")
	end

	local granted, problem = pcall(options.grant, player, eggId, pets)
	if not granted then
		options.report(`[EggHatch] grant failed: {problem}`)
		if options.refund then
			options.refund(player, eggId, amount)
		end
		return refuse("Something went wrong, please try again")
	end
	return { ok = true, eggId = eggId, pets = pets }
end

-- eggId and amount come from the client, so never trust them.
function HatchSession.request(self: any, player: any, eggId: any, amount: any): Result
	local egg = if type(eggId) == "string" then self.options.eggs[eggId] else nil
	if not egg then
		return refuse("Unknown egg")
	end
	local maxAmount = self.options.maxAmount or 3
	if type(amount) ~= "number" or amount % 1 ~= 0 or amount < 1 or amount > maxAmount then
		return refuse("Invalid amount")
	end
	if self.busy[player] or self.options.clock() < (self.readyAt[player] or 0) then
		return refuse("Slow down!")
	end

	self.busy[player] = true
	local ran, result = pcall(hatch, self, player, eggId, egg, amount)
	self.busy[player] = nil
	self.readyAt[player] = self.options.clock() + (self.options.cooldown or 1)
	if not ran then
		self.options.report(`[EggHatch] hatch failed: {result}`)
		return refuse("Something went wrong, please try again")
	end
	return result
end

function HatchSession.forget(self: any, player: any)
	self.busy[player] = nil
	self.readyAt[player] = nil
end

return HatchSession
