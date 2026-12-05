--!strict
local Utils = {}

function Utils.clamp(value: number, minVal: number, maxVal: number): number
    return math.max(minVal, math.min(maxVal, value))
end

return Utils
