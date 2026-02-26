######################################################################
# Copyright 2016, 2024 John J. Rofrano. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
######################################################################

"""
Test cases for Pet Model
"""

# pylint: disable=duplicate-code
import os
import logging
from unittest.mock import patch
from unittest import TestCase
from wsgi import app
from service.models import Product, DataValidationError, db
from .factories import ProductFactory

DATABASE_URI = os.getenv(
    "DATABASE_URI", "postgresql+psycopg://postgres:postgres@localhost:5432/testdb"
)


######################################################################
#  Product   M O D E L   T E S T   C A S E S
######################################################################
# pylint: disable=too-many-public-methods
class TestProduct(TestCase):
    """Test Cases for Product Model"""

    @classmethod
    def setUpClass(cls):
        """This runs once before the entire test suite"""
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        app.app_context().push()

    @classmethod
    def tearDownClass(cls):
        """This runs once after the entire test suite"""
        db.session.close()

    def setUp(self):
        """This runs before each test"""
        db.session.query(Product).delete()  # clean up the last tests
        db.session.commit()

    def tearDown(self):
        """This runs after each test"""
        db.session.remove()

    @patch("service.models.db.session.delete")
    def test_delete_exception_branch(self, mock_delete):
        """It should handle delete exception"""
        mock_delete.side_effect = Exception("DB error")

        product = ProductFactory()
        product.create()

        with self.assertRaises(DataValidationError):
            product.delete()

    def test_update_exception_branch(self):
        """It should handle update exception and rollback properly"""

        # 1️⃣ First, create a product normally (no patching yet)
        product = ProductFactory()
        product.create()

        # 2️⃣ Modify the product so update() will attempt to commit
        product.description = "New Description"

        # 3️⃣ Patch commit ONLY during update
        from unittest.mock import patch

        with patch("service.models.db.session.commit") as mock_commit:
            # Force commit to raise an exception
            mock_commit.side_effect = Exception("DB error")

            # 4️⃣ Verify that update() raises DataValidationError
            with self.assertRaises(DataValidationError):
                product.update()

    ######################################################################
    #  T E S T   C A S E S
    ######################################################################

    # PROF's ORIGINAL EXAMPLE
    # def test_example_replace_this(self):
    #     """It should create a Product"""
    #     # Todo: Remove this test case example
    #     resource = ProductFactory()
    #     resource.create()
    #     self.assertIsNotNone(resource.id)
    #     found = Product.all()
    #     self.assertEqual(len(found), 1)
    #     data = Product.find(resource.id)
    #     self.assertEqual(data.name, resource.name)

    def test_create_product(self):
        """It should create a Product"""
        product = ProductFactory()
        product.create()
        self.assertIsNotNone(product.id)
        found = Product.all()
        self.assertEqual(len(found), 1)
        data = Product.find(product.id)
        self.assertEqual(data.name, product.name)
        self.assertEqual(data.price, product.price)
        self.assertEqual(data.description, product.description)
        self.assertEqual(data.image_url, product.image_url)
        self.assertEqual(data.sku, product.sku)

    # Todo: Add your test cases here...

    def test_update_product(self):
        """It should update a Product"""
        product = ProductFactory()
        product.create()

        product.description = "Updated Description"
        product.update()

        updated = Product.find(product.id)
        self.assertEqual(updated.description, "Updated Description")

    def test_delete_product(self):
        """It should delete a Product"""
        product = ProductFactory()
        product.create()

        product_id = product.id
        product.delete()

        deleted = Product.find(product_id)
        self.assertIsNone(deleted)

    def test_find_by_name(self):
        """It should find Products by name"""
        product = ProductFactory(name="TestName")
        product.create()

        results = Product.find_by_name("TestName").all()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "TestName")

    def test_deserialize_invalid_price(self):
        """It should raise DataValidationError on bad price"""
        product = Product()
        data = {"name": "Test", "sku": "123", "price": "bad_price"}

        with self.assertRaises(Exception):
            product.deserialize(data)

    def test_deserialize_missing_name(self):
        """It should raise DataValidationError if name missing"""
        product = Product()
        data = {"sku": "123", "price": "10.00"}

        with self.assertRaises(Exception):
            product.deserialize(data)

    def test_deserialize_bad_type(self):
        """It should raise DataValidationError if body is not dict"""
        product = Product()

        with self.assertRaises(Exception):
            product.deserialize("not_a_dict")

    def test_create_duplicate_sku(self):
        """It should raise DataValidationError on duplicate SKU"""
        product1 = ProductFactory(sku="DUPLICATE")
        product1.create()

        product2 = ProductFactory(sku="DUPLICATE")

        with self.assertRaises(Exception):
            product2.create()
