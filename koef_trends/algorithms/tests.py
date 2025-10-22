from trend_coefficient import is_trending, get_trend_level, quick_trend_coefficient

test_data = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8]

print("Quick trend coefficient:", quick_trend_coefficient(test_data))
print("Is trending:", is_trending(test_data))
print("Trend level:", get_trend_level(test_data))