def row_total(grid, row):
    total = 0
    for col in range(len(grid[row])):
        total += grid[row][col]
    return total
