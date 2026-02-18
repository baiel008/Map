from flask import Flask, jsonify
from flask_cors import CORS
import eccodes

app = Flask(__name__)
CORS(app)  # разрешаем запросы с фронта

@app.route('/api/grib-data')
def get_grib_data():
    features = []

    try:
        with open('HRXS85 ECMF 290000.bin', 'rb') as f:
            msg = eccodes.codes_grib_new_from_file(f)

            if msg is None:
                return jsonify({"error": "Файл пустой или не читается"}), 400

            latitudes  = eccodes.codes_get_array(msg, 'latitudes')
            longitudes = eccodes.codes_get_array(msg, 'longitudes')
            values     = eccodes.codes_get_array(msg, 'values')

            # Выводим в консоль чтобы понять что за данные
            print(f"Всего точек: {len(values)}")
            print(f"Мин значение: {min(values)}")
            print(f"Макс значение: {max(values)}")
            print(f"Первые 5 точек: {list(zip(latitudes[:5], longitudes[:5], values[:5]))}")

            # Находим мин и макс для нормализации
            valid_values = [v for v in values if v < 9998]
            min_val = min(valid_values)
            max_val = max(valid_values)

            step = 3  # каждую 3-ю точку
            for i in range(0, len(latitudes), step):
                if values[i] < 9998:
                    # Нормализуем значение от 0 до 1 (нужно для heatmap)
                    normalized = (float(values[i]) - min_val) / (max_val - min_val)
                    features.append({
                        "lat": round(float(latitudes[i]), 3),
                        "lon": round(float(longitudes[i]), 3),
                        "value": round(float(values[i]), 2),
                        "intensity": round(normalized, 4)  # 0.0 - 1.0
                    })

            eccodes.codes_release(msg)

    except FileNotFoundError:
        return jsonify({"error": "Файл не найден. Проверь путь."}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "count": len(features),
        "points": features
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)