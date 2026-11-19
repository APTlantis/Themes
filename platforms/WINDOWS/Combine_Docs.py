import os

# Directory where your .txt files are stored
directory = r"C:/Users/Administrator/Documents/terminal"

# Output file
output_file = os.path.join(directory, "Combined.json")

with open(output_file, "w", encoding="utf-8") as outfile:
    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            file_path = os.path.join(directory, filename)
            with open(file_path, "r", encoding="utf-8", errors="ignore") as infile:
                outfile.write(infile.read())
                outfile.write("\n\n")  # Add spacing between files

print(f"All caddyfiles files combined into {output_file}")
