#!/bin/bash

# Script para convertir múltiples biblias XML a SQLite
# Uso: ./batch_convert.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$SCRIPT_DIR/output"
PARENT_DIR="$(dirname "$SCRIPT_DIR")"

# Crear directorio de salida si no existe
mkdir -p "$OUTPUT_DIR"

echo "==================================="
echo "Convertidor de Biblias XML a SQLite"
echo "==================================="
echo ""

# Buscar todos los archivos XML en el directorio padre
xml_files=()
while IFS= read -r -d '' file; do
    xml_files+=("$file")
done < <(find "$PARENT_DIR" -maxdepth 1 -name "*.xml" -type f -print0)

if [ ${#xml_files[@]} -eq 0 ]; then
    echo "No se encontraron archivos XML en $PARENT_DIR"
    exit 1
fi

echo "Se encontraron ${#xml_files[@]} archivo(s) XML:"
echo ""

# Mostrar lista de archivos
for i in "${!xml_files[@]}"; do
    filename=$(basename "${xml_files[$i]}")
    echo "  $((i+1)). $filename"
done

echo ""
echo "Convirtiendo archivos..."
echo ""

# Convertir cada archivo
converted=0
failed=0

for xml_file in "${xml_files[@]}"; do
    filename=$(basename "$xml_file")
    name_without_ext="${filename%.xml}"
    
    echo "----------------------------------------"
    echo "Procesando: $filename"
    echo "----------------------------------------"
    
    # Ejecutar el script de conversión
    if python3 "$SCRIPT_DIR/convert.py" "$xml_file" "$name_without_ext"; then
        # Mover el archivo generado al directorio de salida
        if [ -f "$name_without_ext.sqlite" ]; then
            mv "$name_without_ext.sqlite" "$OUTPUT_DIR/"
            echo "✓ Archivo guardado en: $OUTPUT_DIR/$name_without_ext.sqlite"
            ((converted++))
        fi
    else
        echo "✗ Error al convertir $filename"
        ((failed++))
    fi
    echo ""
done

echo "==================================="
echo "Resumen de conversión"
echo "==================================="
echo "Archivos convertidos: $converted"
echo "Archivos fallidos: $failed"
echo ""
echo "Los archivos SQLite se encuentran en:"
echo "$OUTPUT_DIR"
echo ""
echo "Para usar en biblia-nexus, copia los archivos a:"
echo "$(dirname "$PARENT_DIR")/biblia-nexus/assets/biblias/sqlite/"
