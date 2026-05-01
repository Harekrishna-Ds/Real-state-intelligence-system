# from flask import Flask, render_template, request
# import pickle
# import pandas as pd
# import numpy as np
#
# app = Flask(__name__)
#
# # Load data
# data = pd.read_csv("cleaned_data.csv")
#
# # Load model
# model = pickle.load(open("ridgeModel.pkl", "rb"))
#
# # Get locations
# locations = sorted(data['location'].unique())
#
# @app.route('/')
# def index():
#     return render_template('index.html', locations=locations)
#
# @app.route('/predict', methods=['POST'])
# def predict():
#     location = request.form.get('location')
#     bhk = int(request.form.get('bhk'))
#     bath = int(request.form.get('bath'))
#     sqft = float(request.form.get('sqft'))
#
#     # Create dataframe (same format as training)
#     input_df = pd.DataFrame({
#         'location': [location],
#         'total_sqft': [sqft],
#         'bath': [bath],
#         'bhk': [bhk]
#     })
#
#     # Predict
#     prediction = model.predict(input_df)[0]
#
#     return render_template('index.html',
#                            prediction=round(prediction, 2),
#                            locations=locations)
#
# if __name__ == "__main__":
#     app.run(debug=True , port=5001)




# -------------------------------------------


from flask import Flask, render_template, request
import pickle
import pandas as pd

app = Flask(__name__)

# Load model and columns
model = pickle.load(open("ridgeModel.pkl", "rb"))
columns = pickle.load(open("columns.pkl", "rb"))

# Load dataset
data = pd.read_csv("cleaned_data.csv")

# Add price per sqft (if not already present)
data['price_per_sqft'] = data['price'] * 100000 / data['total_sqft']

# Locations list
locations = sorted(data['location'].unique())

@app.route('/')
def index():
    return render_template('index.html', locations=locations)

@app.route('/predict', methods=['POST'])
def predict():
    location = request.form.get('location')
    bhk = int(request.form.get('bhk'))
    bath = int(request.form.get('bath'))
    sqft = float(request.form.get('sqft'))

    # Prepare input
    input_data = [0] * len(columns)

    input_data[columns.index('total_sqft')] = sqft
    input_data[columns.index('bath')] = bath
    input_data[columns.index('bhk')] = bhk

    loc_col = "location_" + location
    if loc_col in columns:
        input_data[columns.index(loc_col)] = 1

    # Predict (in lakhs)
    prediction = model.predict([input_data])[0]

    # Convert to rupees
    price_rupees = prediction * 100000

    # Price range
    low = round(price_rupees * 0.9)
    high = round(price_rupees * 1.1)

    # Location average
    loc_data = data[data['location'] == location]
    avg_price = loc_data['price'].mean() * 100000

    # Price status
    if price_rupees > avg_price * 1.2:
        status = "Overpriced"
    elif price_rupees < avg_price * 0.8:
        status = "Underpriced"
    else:
        status = "Fair Price"

    # Similar houses
    similar = data[
        (data['location'] == location) &
        (data['bhk'] == bhk)
    ][['total_sqft', 'bath', 'price']].head(3)

    similar_houses = similar.to_dict(orient='records')

    # Recommended locations (cheaper)
    recommended = data[data['bhk'] == bhk] \
        .groupby('location')['price'] \
        .mean() \
        .sort_values() \
        .head(5)

    recommended_locations = recommended.index.tolist()

    return render_template(
        'index.html',
        locations=locations,
        prediction=round(price_rupees),
        low=low,
        high=high,
        status=status,
        avg_price=round(avg_price),
        similar=similar_houses,
        recommended=recommended_locations
    )


if __name__ == "__main__":
    app.run(debug=True , port=5001)