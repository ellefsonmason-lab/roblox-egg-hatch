-- Run with: luau tests/run.luau
local HatchCore = require("../src/shared/HatchCore")
local HatchSession = require("../src/server/HatchSession")

local passed = 0
local function test(name, body)
	local ok, problem = pcall(body)
	if not ok then
		error(`FAILED: {name}\n{problem}`, 0)
	end
	passed += 1
	print("ok - " .. name)
end

local egg = {
	name = "Test Egg",
	pets = {
		{ id = "a", name = "A", rarity = "Common", weight = 90 },
		{ id = "b", name = "B", rarity = "Rare", weight = 9 },
		{ id = "c", name = "C", rarity = "Secret", weight = 1 },
	},
}

local function near(a, b, tolerance)
	assert(math.abs(a - b) <= tolerance, `{a} is not close to {b}`)
end

test("odds match the weights and add up to 1", function()
	local odds = HatchCore.getOdds(egg)
	near(odds[1].chance, 0.9, 1e-9)
	near(odds[3].chance, 0.01, 1e-9)
	near(odds[1].chance + odds[2].chance + odds[3].chance, 1, 1e-9)
end)

test("luck raises rare odds only", function()
	local odds = HatchCore.getOdds(egg, 2)
	near(odds[1].chance, 90 / 110, 1e-9)
	near(odds[3].chance, 2 / 110, 1e-9)
end)

test("200,000 rolls match the shown odds", function()
	math.randomseed(12345)
	local counts = { a = 0, b = 0, c = 0 }
	for _ = 1, 200000 do
		counts[HatchCore.roll(egg, 2, math.random).id] += 1
	end
	for _, odds in HatchCore.getOdds(egg, 2) do
		near(counts[odds.id] / 200000, odds.chance, 0.005)
	end
end)

test("rolls at both ends of the range are safe", function()
	assert(HatchCore.roll(egg, 1, function() return 0 end).id == "a")
	assert(HatchCore.roll(egg, 1, function() return 1 end).id == "c")
end)

test("chances are formatted for people", function()
	assert(HatchCore.formatChance(1) == "100%")
	assert(HatchCore.formatChance(0.5) == "50%")
	assert(HatchCore.formatChance(0.019) == "1.9%")
	assert(HatchCore.formatChance(0.0005) == "0.05%")
	assert(HatchCore.formatChance(0.000001) == "1 in 1,000,000")
	assert(HatchCore.formatChance(0.00001) == "1 in 100,000")
end)

test("bad eggs are rejected", function()
	local bad = {
		{ name = "Empty", pets = {} },
		{ name = "Zero", pets = { { id = "a", name = "A", rarity = "R", weight = 0 } } },
		{ name = "NaN", pets = { { id = "a", name = "A", rarity = "R", weight = 0 / 0 } } },
		{ name = "Twice", pets = { egg.pets[1], egg.pets[1] } },
	}
	for _, badEgg in bad do
		assert(not pcall(HatchCore.validateEgg, "bad", badEgg), badEgg.name)
	end
end)

local function setup(overrides)
	local state = { coins = 100, pets = 0, now = 0 }
	local options = {
		eggs = { Test = egg, Paid = { name = "Paid", pets = egg.pets, paidRandom = true } },
		charge = function(_, _, amount)
			if state.coins < amount * 10 then
				return false, "Not enough coins"
			end
			state.coins -= amount * 10
			return true
		end,
		grant = function(_, _, pets) state.pets += #pets end,
		refund = function(_, _, amount) state.coins += amount * 10 end,
		random = math.random,
		clock = function() return state.now end,
		report = function() end,
	}
	for key, value in overrides or {} do
		options[key] = value
	end
	return HatchSession.new(HatchCore, options), state
end

test("a hatch charges once and gives the pets", function()
	local session, state = setup()
	local result = session:request("p", "Test", 3)
	assert(result.ok and #result.pets == 3 and result.pets[1].chanceText)
	assert(state.coins == 70 and state.pets == 3)
end)

test("bad requests cost nothing", function()
	local session, state = setup()
	for _, amount in { 0, -1, 1.5, 4, 0 / 0, math.huge, "1", {} } do
		assert(not session:request("p", "Test", amount).ok, tostring(amount))
	end
	assert(not session:request("p", "Test", nil).ok)
	assert(not session:request("p", "Nope", 1).ok)
	assert(not session:request("p", nil, 1).ok)
	assert(state.coins == 100 and state.pets == 0)
end)

test("cooldown is per player", function()
	local session, state = setup()
	assert(session:request("p", "Test", 1).ok)
	assert(not session:request("p", "Test", 1).ok)
	assert(session:request("q", "Test", 1).ok)
	state.now = 1
	assert(session:request("p", "Test", 1).ok)
end)

test("a second request during a slow payment is refused", function()
	local session
	local inner
	session = setup({
		charge = function()
			inner = session:request("p", "Test", 1)
			return true
		end,
	})
	assert(session:request("p", "Test", 1).ok)
	assert(not inner.ok)
end)

test("a player who can't pay gets nothing", function()
	local session, state = setup()
	state.coins = 5
	local result = session:request("p", "Test", 1)
	assert(not result.ok and result.reason == "Not enough coins")
	assert(state.coins == 5 and state.pets == 0)
end)

test("a failed save refunds the player", function()
	local session, state = setup({ grant = function() error("save failed") end })
	assert(not session:request("p", "Test", 1).ok)
	assert(state.coins == 100)
end)

test("bad luck values don't charge the player", function()
	local session, state = setup({ getLuck = function() return 0 end })
	assert(not session:request("p", "Test", 1).ok)
	assert(state.coins == 100)
end)

test("paid eggs are blocked unless allowed", function()
	local session, state = setup()
	assert(not session:request("p", "Paid", 1).ok)
	assert(state.coins == 100)
	session = setup({ allowPaidRandom = function() return true end })
	assert(session:request("p", "Paid", 1).ok)
end)

print(`\n{passed} tests passed`)
