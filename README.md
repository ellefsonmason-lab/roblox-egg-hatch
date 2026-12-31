# roblox-egg-hatch

An egg hatching kit for Roblox games: weighted odds, luck, server-side checks and a hatch screen.

- **The server picks the pets.** The client only asks to hatch, so exploiters can't choose what they get.
- **The odds shown are the odds used.** Both come from the same function, luck included.
- **Payments are handled safely.** There's a cooldown, double requests are refused, and players are refunded if saving a pet fails.
- **You keep your own currency and inventory.** The kit calls your functions for both.

This is an early version. The odds and server rules have automated tests; the hatch screen doesn't.

## Try the demo

With [Rojo](https://rojo.space) installed:

```
rojo build -o egg-hatch.rbxlx
```

Open `egg-hatch.rbxlx` in Roblox Studio and press Play. You start with 500 demo coins.

## Add it to your game

| Folder | Where it goes |
| --- | --- |
| `src/shared` | `ReplicatedStorage.EggHatch` |
| `src/server` | `ServerScriptService.EggHatchServer` |
| `src/client` | `StarterPlayer.StarterPlayerScripts.EggHatchClient` |

Without Rojo, make a Folder with each name and add a ModuleScript for each file, named without `.luau`.

**1. Set up your eggs** in `EggConfig`. Weights are relative and don't need to add up to 100. Add `image = "rbxassetid://..."` to show a pet picture.

**2. Start it from a server Script:**

```lua
local HatchService = require(game.ServerScriptService.EggHatchServer.HatchService)

HatchService.start({
	-- Check the price and take the payment.
	charge = function(player, eggId, amount)
		return true
	end,
	-- Save the pets. Each has an id, name and rarity.
	grant = function(player, eggId, pets) end,
	-- Give the payment back if grant errors.
	refund = function(player, eggId, amount) end,

	-- Optional
	getLuck = function(player) return 1 end,
	cooldown = 1,
	maxAmount = 3,
})
```

**3. Hatch from a LocalScript** in `StarterPlayerScripts`:

```lua
local eggHatch = game.ReplicatedStorage:WaitForChild("EggHatch")
local HatchScreen = require(script.Parent:WaitForChild("EggHatchClient"):WaitForChild("HatchScreen"))

local result = eggHatch:WaitForChild("RequestHatch"):InvokeServer("Starter", 1)
if result.ok then
	HatchScreen.play(result.pets)
else
	print(result.reason)
end
```

See `example/` for a full working setup.

## How luck works

Luck multiplies the weight of every pet except the most common. With 2x luck, a pet with weight 1 counts as 2. `GetOdds` returns each player's real odds, luck included.

## If players can pay Robux

Set `paidRandom = true` on any egg that can be hatched with Robux, or with currency bought with Robux. The kit then blocks players whose region restricts paid random items. Show the odds before they buy, and check Roblox's current rules on paid random items.

## Tests

With the [Luau](https://github.com/luau-lang/luau/releases) command line tool:

```
luau tests/run.luau
```

## Contributing

Bug reports and pull requests are welcome. Run the tests first, and add one if you change the odds or the server rules.

## License

[MIT](LICENSE)
