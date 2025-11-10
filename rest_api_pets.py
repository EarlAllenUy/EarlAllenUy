from flask import Flask, request
from flask_restful import Resource, Api, reqparse
from flask_sqlalchemy import SQLAlchemy

# --- 1. SETUP ---
# Create the main Flask application instance
app = Flask(__name__)
# Configure SQLite database path
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pets.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Initialize SQLAlchemy and Flask-RESTful
db = SQLAlchemy(app)
api = Api(app)

# --- 2. DATABASE MODEL (The Pet Resource) ---
class PetModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    species = db.Column(db.String(80), nullable=False)
    age = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f'<Pet {self.name}>'

    def to_json(self):
        """Returns the pet data as a serializable dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'species': self.species,
            'age': self.age
        }

# Create the database and tables if they don't exist
with app.app_context():
    db.create_all() 

# --- 3. INPUT VALIDATION (reqparse) ---
parser = reqparse.RequestParser()
parser.add_argument(
    'name',
    type=str,
    required=True,
    help="Name is required and cannot be blank.",
    location='json'
)
parser.add_argument(
    'species',
    type=str,
    required=True,
    help="Species is required and cannot be blank.",
    location='json'
)
parser.add_argument(
    'age',
    type=int,
    required=True,
    help="Age is required and must be an integer.",
    location='json'
)

# --- 4. RESOURCE DEFINITION (CRUD for a Single Pet) ---

class Pet(Resource):
    def get_pet_by_identifier(self, identifier):
        """Helper function to find pet by name (string) or ID (int)."""
        # Try to cast the identifier to an integer (for ID lookup)
        try:
            pet_id = int(identifier)
            return PetModel.query.filter_by(id=pet_id).first()
        except ValueError:
            # If casting fails, treat it as the name
            return PetModel.query.filter_by(name=identifier).first()

    def get(self, identifier):
        """GET a single pet by name or ID."""
        pet = self.get_pet_by_identifier(identifier)
        if pet:
            return pet.to_json(), 200
        return {'message': f"Pet identified by '{identifier}' not found."}, 404

    def put(self, identifier):
        """PUT (Update) an existing pet by name or ID."""
        data = parser.parse_args()
        pet = self.get_pet_by_identifier(identifier)

        if pet:
            # UPDATE
            pet.species = data['species']
            pet.age = data['age']
            db.session.commit()
            return {'message': 'Pet updated successfully.', 'pet': pet.to_json()}, 200
        else:
            # CREATE (if using PUT on a non-existent resource)
            new_pet = PetModel(name=data['name'], species=data['species'], age=data['age'])
            try:
                db.session.add(new_pet)
                db.session.commit()
                return {'message': 'New pet created successfully.', 'pet': new_pet.to_json()}, 201
            except Exception as e:
                db.session.rollback()
                return {'message': f"An error occurred creating the pet: {e}"}, 500


    def delete(self, identifier):
        """DELETE an existing pet by name or ID."""
        pet = self.get_pet_by_identifier(identifier)
        if pet:
            db.session.delete(pet)
            db.session.commit()
            return {'message': f"Pet '{pet.name}' deleted successfully."}, 204
        return {'message': f"Pet identified by '{identifier}' not found."}, 404

# --- 5. RESOURCE DEFINITION (CRUD for the Collection) ---
class PetList(Resource):
    def get(self):
        """GET all pets."""
        pets = PetModel.query.all()
        return {'pets': [pet.to_json() for pet in pets]}, 200

    def post(self):
        """POST a new pet (create operation)."""
        data = parser.parse_args()

        # Check if a pet with this name already exists
        if PetModel.query.filter_by(name=data['name']).first():
            return {'message': f"A pet named '{data['name']}' already exists."}, 400

        # Create and save the new pet
        new_pet = PetModel(name=data['name'], species=data['species'], age=data['age'])
        try:
            db.session.add(new_pet)
            db.session.commit()
            return {'message': 'New pet created successfully.', 'pet': new_pet.to_json()}, 201
        except Exception as e:
            db.session.rollback()
            return {'message': f"An error occurred creating the pet: {e}"}, 500

# --- 6. ROUTE REGISTRATION ---
# GET all pets, POST new pet
api.add_resource(PetList, '/pets')
# NEW: Route takes any string/int and passes it as 'identifier'
api.add_resource(Pet, '/pets/<string:identifier>')

# --- 7. RUN THE APP ---
if __name__ == '__main__':
    app.run(debug=True)
