--!strict
-- Call HatchService.start once from a server Script.

local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local eggHatch = ReplicatedStorage:WaitForChild("EggHatch")
local HatchCore = require(eggHatch.HatchCore)
local EggConfig = require(eggHatch.EggConfig)
local HatchSession = require(script.Parent.HatchSession)

export type StartOptions = {
	charge: (player: Player, eggId: string, amount: number) -> (boolean, string?),
	grant: (player: Player, eggId: string, pets: { any }) -> (),
	refund: ((player: Player, eggId: string, amount: number) -> ())?,
	getLuck: ((player: Player) -> number)?,
	cooldown: number?,
	maxAmount: number?,
}

local HatchService = {}

-- Some regions don't allow paid random items. If the check fails, say no.
local function allowPaidRandom(player: Player): boolean
	local ok, policy = pcall(function()
		return PolicyService:GetPolicyInfoForPlayerAsync(player)
	end)
	return ok and policy.ArePaidRandomItemsRestricted == false
end

local function makeRemote(name: string): RemoteFunction
	local remote = Instance.new("RemoteFunction")
	remote.Name = name
	return remote
end

function HatchService.start(options: StartOptions)
	local generator = Random.new()
	local session = HatchSession.new(HatchCore, {
		eggs = EggConfig,
		charge = options.charge,
		grant = options.grant,
		refund = options.refund,
		getLuck = options.getLuck,
		cooldown = options.cooldown,
		maxAmount = options.maxAmount,
		allowPaidRandom = allowPaidRandom,
		random = function()
			return generator:NextNumber()
		end,
		clock = os.clock,
		report = function(message)
			warn(message)
		end,
	})

	local hatchRemote = makeRemote("RequestHatch")
	hatchRemote.OnServerInvoke = function(player, eggId, amount)
		return session:request(player, eggId, amount)
	end
	local oddsRemote = makeRemote("GetOdds")
	oddsRemote.OnServerInvoke = function(player, eggId)
		return session:getOdds(player, eggId)
	end
	hatchRemote.Parent = eggHatch
	oddsRemote.Parent = eggHatch

	Players.PlayerRemoving:Connect(function(player)
		session:forget(player)
	end)
end

return HatchService
