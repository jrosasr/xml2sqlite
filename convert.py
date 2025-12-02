#!/usr/bin/env python3
"""
Convertidor de Biblias en formato XML a SQLite
Convierte archivos XML de biblias al formato SQLite usado por la aplicación biblia-nexus
"""

import xml.etree.ElementTree as ET
import sqlite3
import sys
import os
from pathlib import Path


def create_database_schema(conn):
    """Crea el esquema de la base de datos SQLite"""
    cursor = conn.cursor()
    
    # Crear tabla testament
    cursor.execute('''
        CREATE TABLE testament (
            id INTEGER NOT NULL,
            name VARCHAR(50),
            PRIMARY KEY (id)
        )
    ''')
    
    # Crear tabla book
    cursor.execute('''
        CREATE TABLE book (
            id INTEGER NOT NULL,
            testament_id INTEGER,
            name VARCHAR(50),
            abbreviation VARCHAR(5),
            PRIMARY KEY (id),
            FOREIGN KEY(testament_id) REFERENCES testament (id)
        )
    ''')
    
    # Crear tabla verse
    cursor.execute('''
        CREATE TABLE verse (
            id INTEGER NOT NULL,
            book_id INTEGER,
            chapter INTEGER,
            verse INTEGER,
            text TEXT,
            PRIMARY KEY (id),
            FOREIGN KEY(book_id) REFERENCES book (id)
        )
    ''')
    
    # Crear tabla metadata
    cursor.execute('''
        CREATE TABLE metadata (
            "key" VARCHAR(255) NOT NULL,
            value VARCHAR(255),
            PRIMARY KEY ("key")
        )
    ''')
    
    # Crear índices
    cursor.execute('CREATE INDEX ix_book_abbreviation ON book (abbreviation)')
    cursor.execute('CREATE INDEX ix_book_name ON book (name)')
    cursor.execute('CREATE INDEX ix_metadata_key ON metadata ("key")')
    cursor.execute('CREATE INDEX ix_verse_book_id ON verse (book_id)')
    cursor.execute('CREATE INDEX ix_verse_chapter ON verse (chapter)')
    cursor.execute('CREATE INDEX ix_verse_id ON verse (id)')
    cursor.execute('CREATE INDEX ix_verse_text ON verse (text)')
    cursor.execute('CREATE INDEX ix_verse_verse ON verse (verse)')
    
    # Insertar testamentos
    cursor.execute('INSERT INTO testament (id, name) VALUES (1, "Antiguo Testamento")')
    cursor.execute('INSERT INTO testament (id, name) VALUES (2, "Nuevo Testamento")')
    
    conn.commit()


def clean_text(text):
    """Limpia el texto eliminando espacios en blanco innecesarios"""
    if text is None:
        return ""
    # Reemplazar múltiples espacios y saltos de línea por un solo espacio
    return ' '.join(text.split()).strip()


def get_abbreviation(book_name):
    """Genera una abreviatura para el nombre del libro"""
    # Diccionario de abreviaciones conocidas
    abbreviations = {
        'Génesis': 'Gn', 'Éxodo': 'Ex', 'Levítico': 'Lv', 'Números': 'Nm', 'Deuteronomio': 'Dt',
        'Josué': 'Jos', 'Jueces': 'Jue', 'Rut': 'Rt', '1 Samuel': '1S', '2 Samuel': '2S',
        '1 Reyes': '1R', '2 Reyes': '2R', '1 Crónicas': '1Cr', '2 Crónicas': '2Cr',
        'Esdras': 'Esd', 'Nehemías': 'Neh', 'Ester': 'Est', 'Job': 'Job', 'Salmos': 'Sal',
        'Proverbios': 'Pr', 'Eclesiastés': 'Ec', 'Cantares': 'Cnt', 'Isaías': 'Is',
        'Jeremías': 'Jer', 'Lamentaciones': 'Lm', 'Ezequiel': 'Ez', 'Daniel': 'Dn',
        'Oseas': 'Os', 'Joel': 'Jl', 'Amós': 'Am', 'Abdías': 'Abd', 'Jonás': 'Jon',
        'Miqueas': 'Miq', 'Nahúm': 'Nah', 'Habacuc': 'Hab', 'Sofonías': 'Sof',
        'Hageo': 'Hag', 'Zacarías': 'Zac', 'Malaquías': 'Mal',
        'Mateo': 'Mt', 'Marcos': 'Mc', 'Lucas': 'Lc', 'Juan': 'Jn', 'Hechos': 'Hch',
        'Romanos': 'Ro', '1 Corintios': '1Co', '2 Corintios': '2Co', 'Gálatas': 'Gá',
        'Efesios': 'Ef', 'Filipenses': 'Fil', 'Colosenses': 'Col', '1 Tesalonicenses': '1Ts',
        '2 Tesalonicenses': '2Ts', '1 Timoteo': '1Ti', '2 Timoteo': '2Ti', 'Tito': 'Tit',
        'Filemón': 'Flm', 'Hebreos': 'Heb', 'Santiago': 'Stg', '1 Pedro': '1P',
        '2 Pedro': '2P', '1 Juan': '1Jn', '2 Juan': '2Jn', '3 Juan': '3Jn',
        'Judas': 'Jud', 'Apocalipsis': 'Ap'
    }
    
    return abbreviations.get(book_name, book_name[:3].upper())


def get_testament_id(book_number):
    """Determina el testamento basado en el número del libro"""
    # Libros 1-39: Antiguo Testamento
    # Libros 40-66: Nuevo Testamento
    return 1 if book_number <= 39 else 2


def convert_xml_to_sqlite(xml_file, output_file, bible_name=None):
    """
    Convierte un archivo XML de biblia a formato SQLite
    
    Args:
        xml_file: Ruta al archivo XML de entrada
        output_file: Ruta al archivo SQLite de salida
        bible_name: Nombre de la versión de la biblia (opcional)
    """
    print(f"Convirtiendo {xml_file} a {output_file}...")
    
    # Parsear el XML
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
    except Exception as e:
        print(f"Error al parsear el archivo XML: {e}")
        return False
    
    # Crear la base de datos
    if os.path.exists(output_file):
        os.remove(output_file)
    
    conn = sqlite3.connect(output_file)
    create_database_schema(conn)
    cursor = conn.cursor()
    
    # Agregar metadata
    if bible_name is None:
        bible_name = Path(xml_file).stem
    
    cursor.execute('INSERT INTO metadata ("key", value) VALUES (?, ?)', ('name', bible_name))
    cursor.execute('INSERT INTO metadata ("key", value) VALUES (?, ?)', ('version', '1.0'))
    
    # Procesar libros
    verse_id = 1
    book_number = 0
    
    for biblebook in root.findall('BIBLEBOOK'):
        book_number += 1
        book_name = biblebook.get('bname')
        testament_id = get_testament_id(book_number)
        abbreviation = get_abbreviation(book_name)
        
        print(f"  Procesando libro {book_number}: {book_name}")
        
        # Insertar libro
        cursor.execute(
            'INSERT INTO book (id, testament_id, name, abbreviation) VALUES (?, ?, ?, ?)',
            (book_number, testament_id, book_name, abbreviation)
        )
        
        # Procesar capítulos
        for chapter in biblebook.findall('CHAPTER'):
            chapter_number = int(chapter.get('cnumber'))
            
            # Procesar versículos
            for vers in chapter.findall('VERS'):
                verse_number = int(vers.get('vnumber'))
                verse_text = clean_text(vers.text)
                
                # Solo insertar si el versículo tiene texto
                if verse_text:
                    cursor.execute(
                        'INSERT INTO verse (id, book_id, chapter, verse, text) VALUES (?, ?, ?, ?, ?)',
                        (verse_id, book_number, chapter_number, verse_number, verse_text)
                    )
                    verse_id += 1
    
    conn.commit()
    conn.close()
    
    print(f"✓ Conversión completada: {output_file}")
    print(f"  Total de libros: {book_number}")
    print(f"  Total de versículos: {verse_id - 1}")
    
    return True


def main():
    """Función principal"""
    if len(sys.argv) < 2:
        print("Uso: python convert.py <archivo_xml> [nombre_biblia]")
        print("\nEjemplo:")
        print("  python convert.py 'Traducción en Lenguaje Actual.xml' 'TLA'")
        print("  python convert.py 'Reina-Valera 1960.xml'")
        sys.exit(1)
    
    xml_file = sys.argv[1]
    
    if not os.path.exists(xml_file):
        print(f"Error: El archivo {xml_file} no existe")
        sys.exit(1)
    
    # Determinar el nombre de salida
    bible_name = sys.argv[2] if len(sys.argv) > 2 else Path(xml_file).stem
    output_file = f"{bible_name}.sqlite"
    
    # Convertir
    success = convert_xml_to_sqlite(xml_file, output_file, bible_name)
    
    if success:
        print(f"\n✓ Archivo creado exitosamente: {output_file}")
        print(f"\nPuedes mover este archivo a:")
        print(f"  ../biblia-nexus/assets/biblias/sqlite/")
    else:
        print("\n✗ La conversión falló")
        sys.exit(1)


if __name__ == '__main__':
    main()
