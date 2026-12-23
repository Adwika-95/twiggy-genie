# Twiggy Genie - Database Design

## Database

PostgreSQL

## 1. User Management

### users

- id (Primary Key)
- name
- email (Unique)
- password_hash
- created_at

### user_profiles

- user_id (Primary Key, Foreign Key)
- diet
- allergens
- city
- budget
- delivery_address
- latitude
- longitude

## 2. Restaurant and Menu Management

### restaurants

- id (Primary Key)
- name
- city
- cuisine
- description
- latitude
- longitude
- rating
- open_hours
- is_open
- price_band

### dishes

- id (Primary Key)
- restaurant_id (Foreign Key)
- name
- veg_type
- jain_friendly
- spice_level
- allergens
- price
- prep_minutes
- rating

## 3. Cart Management

### carts

- id (Primary Key)
- user_id (Foreign Key)
- restaurant_id (Foreign Key)
- status
- created_at
- updated_at

### cart_items

- id (Primary Key)
- cart_id (Foreign Key)
- dish_id (Foreign Key)
- quantity
- unit_price

## 4. Order Management

### orders

- id (Primary Key)
- user_id (Foreign Key)
- restaurant_id (Foreign Key)
- status
- total_amount
- delivery_address
- created_at

### order_items

- id (Primary Key)
- order_id (Foreign Key)
- dish_id (Foreign Key)
- dish_name
- quantity
- unit_price

## 5. Security and Confirmation

### confirmations

- id (Primary Key)
- user_id (Foreign Key)
- cart_id (Foreign Key)
- expires_at
- used_at

### auth_tokens

- id (Primary Key)
- user_id (Foreign Key)
- token_hash
- expires_at
- created_at

## 6. Order Tracking

### order_status_events

- id (Primary Key)
- order_id (Foreign Key)
- status
- created_at

## Important Constraints

1. Every cart and order belongs to a specific user.
2. A cart contains dishes from only one restaurant.
3. A dish must belong to an existing restaurant.
4. A confirmation ID must belong to the requesting user.
5. Expired or previously used confirmation IDs cannot place orders.
6. Diet and allergen restrictions must be checked by the backend.
7. Order item prices must remain unchanged after an order is placed.
