-- Use the article front matter for both the menu and the archive.
local stringify = pandoc.utils.stringify

function Meta(meta)
  if not meta.archive then return end
  local questions = {}
  for _, file in ipairs(pandoc.system.list_directory(".")) do
    if file:match("%.qmd$") and file ~= "index.qmd" then
      local input = assert(io.open(file, "r"))
      local info = pandoc.read(input:read("*a"), "markdown").meta
      input:close()
      if not info.draft then
        local iso = stringify(assert(info.date, file .. " needs a date"))
        local year, month, day = iso:match("^(%d%d%d%d)%-(%d%d)%-(%d%d)$")
        assert(year, file .. " needs a YYYY-MM-DD date")
        local monthName = os.date("%B", os.time{year=year, month=month, day=day})
        table.insert(questions, {
          slug = file:sub(1, -5),
          title = assert(info.title, file .. " needs a title"),
          url = file:gsub("%.qmd$", ".html"),
          author = assert(info.author, file .. " needs an author"),
          keywords = info.keywords,
          iso = iso,
          published = monthName .. " " .. tonumber(day) .. ", " .. year
        })
      end
    end
  end
  table.sort(questions, function(a, b)
    if a.iso == b.iso then return a.url < b.url end
    return a.iso > b.iso
  end)
  local menu = {featured = {}, published = {}}
  for _, slug in ipairs(meta.featured) do
    table.insert(menu.featured, stringify(slug))
  end
  for _, item in ipairs(questions) do
    table.insert(menu.published, {
      slug = item.slug, title = stringify(item.title), author = stringify(item.author),
      keywords = item.keywords and stringify(item.keywords) or "", date = item.iso
    })
  end
  local output = assert(io.open("_menu.json", "w"))
  output:write(quarto.json.encode(menu))
  output:close()
  meta.questions = questions
  return meta
end

-- Keep each long display equation scrollable from the keyboard.
local equation = 0
function Para(block)
  local first = block.content[1]
  if #block.content == 1 and first.t == "Math" and first.mathtype == "DisplayMath" then
    equation = equation + 1
    return pandoc.Div({block}, pandoc.Attr("", {"equation"}, {
      {"tabindex", "0"}, {"role", "region"},
      {"aria-label", "Equation " .. equation .. ", scroll horizontally if needed"}
    }))
  end
end
