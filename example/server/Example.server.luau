--!strict
-- Demo only: coins and pets live in memory and reset when the player leaves.
-- In your game, use your own currency and saved inventory here instead.

local Players = game:GetService("Players")
local ServerScriptService = game:GetService("ServerScriptService")

local HatchService = require(ServerScriptService.EggHatchServer.HatchService)

local PRICES: { [string]: number } = { Starter = 10 }

local function addPlayer(player: Player)
	if player:FindFirstChild("leaderstats") then
		return
	end
	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	local coins = Instance.new("IntValue")
	coins.Name = "Coins"
	coins.Value = 500
	coins.Parent = stats
	local pets = Instance.new("IntValue")
	pets.Name = "Pets"
	pets.Parent = stats
	stats.Parent = player
end

local function getStat(player: Player, name: string): IntValue
	return (player :: any).leaderstats[name]
end

Players.PlayerAdded:Connect(addPlayer)
for _, player in Players:GetPlayers() do
	addPlayer(player)
end

HatchService.start({
	charge = function(player, eggId, amount)
		local coins = getStat(player, "Coins")
		local price = PRICES[eggId] * amount
		if coins.Value < price then
			return false, "Not enough coins"
		end
		coins.Value -= price
		return true, nil
	end,
	refund = function(player, eggId, amount)
		getStat(player, "Coins").Value += PRICES[eggId] * amount
	end,
	grant = function(player, _eggId, pets)
		getStat(player, "Pets").Value += #pets
	end,
})
