std = "lua51"
max_line_length = 120
exclude_files = { "tools/**", ".luacheckrc", "LibStub/**" }
-- The kit reads the game through guarded lookups; undefined game globals are expected.
ignore = { "113" }
