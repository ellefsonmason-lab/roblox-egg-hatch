--!strict
-- Demo only: two hatch buttons and a list of the egg's odds.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local eggHatch = ReplicatedStorage:WaitForChild("EggHatch")
local requestHatch = eggHatch:WaitForChild("RequestHatch") :: RemoteFunction
local getOdds = eggHatch:WaitForChild("GetOdds") :: RemoteFunction
local HatchScreen = require(script.Parent:WaitForChild("EggHatchClient"):WaitForChild("HatchScreen")) :: any

local EGG_ID = "Starter"

local gui = Instance.new("ScreenGui")
gui.Name = "EggHatchExample"
gui.ResetOnSpawn = false

local oddsLabel = Instance.new("TextLabel")
oddsLabel.AnchorPoint = Vector2.new(0, 0.5)
oddsLabel.BackgroundColor3 = Color3.fromRGB(28, 31, 42)
oddsLabel.Position = UDim2.new(0, 16, 0.5, 0)
oddsLabel.Size = UDim2.fromOffset(220, 150)
oddsLabel.Font = Enum.Font.GothamMedium
oddsLabel.TextColor3 = Color3.new(1, 1, 1)
oddsLabel.TextSize = 16
oddsLabel.Text = "Loading odds..."
oddsLabel.Parent = gui

local function addButton(amount: number, offset: number)
	local label = `Hatch {amount}`
	local button = Instance.new("TextButton")
	button.Name = `Hatch{amount}`
	button.AnchorPoint = Vector2.new(0.5, 1)
	button.BackgroundColor3 = Color3.fromRGB(80, 160, 255)
	button.Position = UDim2.new(0.5, offset, 1, -90)
	button.Size = UDim2.fromOffset(150, 50)
	button.Font = Enum.Font.FredokaOne
	button.TextColor3 = Color3.new(1, 1, 1)
	button.TextSize = 22
	button.Text = label
	button.Parent = gui
	button.Activated:Connect(function()
		local result = requestHatch:InvokeServer(EGG_ID, amount)
		if result.ok then
			HatchScreen.play(result.pets)
		else
			button.Text = result.reason
			task.wait(1)
			button.Text = label
		end
	end)
end

addButton(1, -85)
addButton(3, 85)
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

local lines = {}
for _, odds in getOdds:InvokeServer(EGG_ID) or {} do
	table.insert(lines, `{odds.name}: {odds.text}`)
end
oddsLabel.Text = table.concat(lines, "\n")
