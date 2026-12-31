--!strict
-- The full-screen egg reveal. HatchScreen.play(pets) waits until it closes.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local RARITY_COLORS: { [string]: Color3 } = {
	Common = Color3.fromRGB(190, 198, 210),
	Uncommon = Color3.fromRGB(104, 211, 120),
	Rare = Color3.fromRGB(80, 160, 255),
	Legendary = Color3.fromRGB(255, 190, 60),
	Secret = Color3.fromRGB(255, 80, 110),
}
local SHAKES = 9
local AUTO_CLOSE_SECONDS = 4

local HatchScreen = {}
local playing = false

local function makeLabel(parent: Instance, text: string, y: number, height: number, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(0.05, y)
	label.Size = UDim2.fromScale(0.9, height)
	label.Font = Enum.Font.FredokaOne
	label.Text = text
	label.TextColor3 = color
	label.TextScaled = true
	label.Parent = parent
	return label
end

local function makeSlot(parent: Instance, order: number): (Frame, TextLabel)
	local slot = Instance.new("Frame")
	slot.BackgroundTransparency = 1
	slot.LayoutOrder = order
	slot.Parent = parent
	local egg = makeLabel(slot, "🥚", 0.2, 0.6, Color3.new(1, 1, 1))
	return slot, egg
end

local function reveal(slot: Frame, egg: TextLabel, pet: any)
	egg:Destroy()
	local color = RARITY_COLORS[pet.rarity] or Color3.new(1, 1, 1)

	local card = Instance.new("Frame")
	card.AnchorPoint = Vector2.new(0.5, 0.5)
	card.Position = UDim2.fromScale(0.5, 0.5)
	card.Size = UDim2.fromScale(0.3, 0.3)
	card.BackgroundColor3 = Color3.fromRGB(28, 31, 42)
	card.Parent = slot
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.08, 0)
	corner.Parent = card
	local stroke = Instance.new("UIStroke")
	stroke.Color = color
	stroke.Thickness = 4
	stroke.Parent = card

	if pet.image then
		local picture = Instance.new("ImageLabel")
		picture.BackgroundTransparency = 1
		picture.Position = UDim2.fromScale(0.1, 0.06)
		picture.Size = UDim2.fromScale(0.8, 0.5)
		picture.ScaleType = Enum.ScaleType.Fit
		picture.Image = pet.image
		picture.Parent = card
	else
		makeLabel(card, "🐾", 0.1, 0.42, color)
	end
	makeLabel(card, pet.name, 0.58, 0.15, Color3.new(1, 1, 1))
	makeLabel(card, pet.rarity, 0.74, 0.1, color)
	makeLabel(card, pet.chanceText, 0.86, 0.08, Color3.fromRGB(200, 205, 216))

	local popIn = TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	TweenService:Create(card, popIn, { Size = UDim2.fromScale(0.95, 0.95) }):Play()
end

-- Tap once to skip the shaking, and again to close.
function HatchScreen.play(pets: { any })
	if playing or #pets == 0 then
		return
	end
	playing = true

	local gui = Instance.new("ScreenGui")
	gui.Name = "HatchScreen"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 100

	local background = Instance.new("TextButton")
	background.AutoButtonColor = false
	background.BackgroundColor3 = Color3.new(0, 0, 0)
	background.BackgroundTransparency = 0.35
	background.Size = UDim2.fromScale(1, 1)
	background.Text = ""
	background.Parent = gui
	local taps = 0
	background.Activated:Connect(function()
		taps += 1
	end)

	local columns = math.min(#pets, 4)
	local rows = math.ceil(#pets / columns)
	local holder = Instance.new("Frame")
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.BackgroundTransparency = 1
	holder.Position = UDim2.fromScale(0.5, 0.5)
	holder.Size = UDim2.fromScale(0.9, 0.7)
	holder.Parent = background
	local shape = Instance.new("UIAspectRatioConstraint")
	shape.AspectRatio = (columns * 0.8) / rows
	shape.Parent = holder
	local grid = Instance.new("UIGridLayout")
	grid.CellPadding = UDim2.new()
	grid.CellSize = UDim2.fromScale(1 / columns, 1 / rows)
	grid.HorizontalAlignment = Enum.HorizontalAlignment.Center
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = holder

	local slots = {}
	for index in pets do
		local slot, egg = makeSlot(holder, index)
		slots[index] = { slot = slot, egg = egg }
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	for shake = 1, SHAKES do
		if taps > 0 then
			break
		end
		local angle = (if shake % 2 == 0 then 1 else -1) * (4 + shake * 2)
		for _, entry in slots do
			TweenService:Create(entry.egg, TweenInfo.new(0.12), { Rotation = angle }):Play()
		end
		task.wait(0.14)
	end

	for index, pet in pets do
		reveal(slots[index].slot, slots[index].egg, pet)
	end

	local tapsAtReveal = taps
	local closeAt = os.clock() + AUTO_CLOSE_SECONDS
	while taps == tapsAtReveal and os.clock() < closeAt do
		task.wait()
	end
	gui:Destroy()
	playing = false
end

return HatchScreen
