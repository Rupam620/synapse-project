#!/bin/bash
set -e

BASE_URL="http://127.0.0.1:8000"

echo "1. Registering Owner..."
OWNER_EMAIL="owner$(date +%s)@swiggy.com"
curl -s -X POST "$BASE_URL/auth/register" -H "Content-Type: application/json" -d "{\"full_name\": \"Owner\", \"email\": \"$OWNER_EMAIL\", \"password\": \"password123\", \"role\": \"owner\"}" > /dev/null

echo "2. Logging in Owner..."
OWNER_TOKEN=$(curl -s -X POST "$BASE_URL/auth/login" -H "Content-Type: application/json" -d "{\"email\": \"$OWNER_EMAIL\", \"password\": \"password123\"}" | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)

echo "3. Creating Restaurant..."
REST_RES=$(curl -s -X POST "$BASE_URL/restaurants/" -H "Authorization: Bearer $OWNER_TOKEN" -H "Content-Type: application/json" -d "{\"name\": \"My Test Cafe\", \"description\": \"Best cafe\", \"address\": \"123 Street\"}")
echo $REST_RES
REST_ID=$(echo $REST_RES | grep -o '"id":[0-9]*' | cut -d':' -f2)

if [ -z "$REST_ID" ]; then
    echo "Failed to create restaurant!"
    exit 1
fi

echo "4. Adding Menu Item..."
MENU_RES=$(curl -s -X POST "$BASE_URL/restaurants/$REST_ID/menu" -H "Authorization: Bearer $OWNER_TOKEN" -H "Content-Type: application/json" -d "{\"name\": \"Coffee\", \"description\": \"Hot coffee\", \"price\": 5.99, \"is_available\": true}")
echo $MENU_RES
MENU_ID=$(echo $MENU_RES | grep -o '"id":[0-9]*' | cut -d':' -f2)

if [ -z "$MENU_ID" ]; then
    echo "Failed to add menu item!"
    exit 1
fi

echo "5. Registering Customer..."
CUST_EMAIL="cust$(date +%s)@swiggy.com"
curl -s -X POST "$BASE_URL/auth/register" -H "Content-Type: application/json" -d "{\"full_name\": \"Customer\", \"email\": \"$CUST_EMAIL\", \"password\": \"password123\", \"role\": \"customer\"}" > /dev/null

echo "6. Logging in Customer..."
CUST_TOKEN=$(curl -s -X POST "$BASE_URL/auth/login" -H "Content-Type: application/json" -d "{\"email\": \"$CUST_EMAIL\", \"password\": \"password123\"}" | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)

echo "7. Viewing Menus..."
curl -s -X GET "$BASE_URL/restaurants/$REST_ID/menu" -H "Authorization: Bearer $CUST_TOKEN"

echo -e "\n8. Placing Order..."
ORDER_RES=$(curl -s -X POST "$BASE_URL/orders/" -H "Authorization: Bearer $CUST_TOKEN" -H "Content-Type: application/json" -d "{\"restaurant_id\": $REST_ID, \"items\": [{\"menu_item_id\": $MENU_ID, \"quantity\": 2}]}")
echo $ORDER_RES

echo -e "\nAll tests completed!"
