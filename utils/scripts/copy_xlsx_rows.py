import pandas as pd

# parametry wejściowe
input_file = r"C:\Users\MiroslawKordiak\PycharmProjects\epo-postal-api-tests\tests\data\address_files\presort_level\24MXD04_AVS_15131_zip5_cart_300std.csv"
output_file = r"C:\Users\MiroslawKordiak\PycharmProjects\epo-postal-api-tests\tests\data\address_files\presort_level\24MXD04_AVS_15131_zip5_cart_1000std.csv"
row_index = 1   # który wiersz (0 = pierwszy, 1 = drugi itd.)
n = 1000000         # ile razy powielić

# wczytaj plik CSV
df = pd.read_csv(input_file)

# wybierz jeden wiersz
row = df.iloc[[row_index]]

# powiel go n razy
repeated = pd.concat([row] * n, ignore_index=True)

# zapisz do nowego pliku CSV
repeated.to_csv(output_file, index=False)

print(f"Zapisano {n} kopii wiersza {row_index} do pliku {output_file}")
