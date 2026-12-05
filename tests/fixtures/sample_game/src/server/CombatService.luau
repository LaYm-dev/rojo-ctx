--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config)

local CombatService = {}

function CombatService.getMaxPlayers(): number
    return Config.MAX_PLAYERS
end

return CombatService
