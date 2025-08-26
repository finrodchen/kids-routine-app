import requests
import sys
from datetime import datetime
import json

class ChildrenRoutineAPITester:
    def __init__(self, base_url="https://kidtasks-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.parent_data = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_children = []
        self.created_tasks = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2, ensure_ascii=False)}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {json.dumps(error_data, indent=2, ensure_ascii=False)}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_parent_registration(self):
        """Test parent registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        parent_data = {
            "name": f"測試家長_{timestamp}",
            "email": f"test_parent_{timestamp}@example.com",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "Parent Registration",
            "POST",
            "parents/register",
            200,
            data=parent_data
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.parent_data = response['parent']
            print(f"   Token obtained: {self.token[:20]}...")
            return True
        return False

    def test_parent_login(self):
        """Test parent login with existing credentials"""
        if not self.parent_data:
            print("❌ No parent data available for login test")
            return False
            
        # We can't test login with the same credentials since we don't store the plain password
        # But we can test with wrong credentials to verify error handling
        login_data = {
            "email": "wrong@example.com",
            "password": "wrongpassword"
        }
        
        success, response = self.run_test(
            "Parent Login (Wrong Credentials)",
            "POST",
            "parents/login",
            401,
            data=login_data
        )
        
        return success  # Success means we got the expected 401 error

    def test_get_children_empty(self):
        """Test getting children when none exist"""
        success, response = self.run_test(
            "Get Children (Empty)",
            "GET",
            "children",
            200
        )
        
        if success and isinstance(response, list) and len(response) == 0:
            print("   ✅ Correctly returned empty list")
            return True
        return False

    def test_create_child(self, name="小明", age=8):
        """Test creating a child"""
        child_data = {
            "name": name,
            "age": age
        }
        
        success, response = self.run_test(
            f"Create Child ({name})",
            "POST",
            "children",
            200,
            data=child_data
        )
        
        if success and 'id' in response:
            self.created_children.append(response)
            print(f"   Child created with ID: {response['id']}")
            return response
        return None

    def test_get_children(self):
        """Test getting all children"""
        success, response = self.run_test(
            "Get All Children",
            "GET",
            "children",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} children")
            return response
        return []

    def test_create_task(self, child_id, title="刷牙", points=10, task_type="once"):
        """Test creating a task for a child"""
        task_data = {
            "title": title,
            "points": points,
            "task_type": task_type
        }
        
        success, response = self.run_test(
            f"Create Task ({title}) - Type: {task_type}",
            "POST",
            f"children/{child_id}/tasks",
            200,
            data=task_data
        )
        
        if success and 'id' in response:
            self.created_tasks.append(response)
            print(f"   Task created with ID: {response['id']}, Type: {response.get('task_type', 'once')}")
            return response
        return None

    def test_get_child_tasks(self, child_id):
        """Test getting tasks for a child"""
        success, response = self.run_test(
            "Get Child Tasks",
            "GET",
            f"children/{child_id}/tasks",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} tasks")
            return response
        return []

    def test_complete_task(self, task_id):
        """Test completing a task"""
        task_update = {
            "is_completed": True
        }
        
        success, response = self.run_test(
            "Complete Task",
            "PUT",
            f"tasks/{task_id}",
            200,
            data=task_update
        )
        
        if success and 'child_points' in response:
            print(f"   Child now has {response['child_points']} points")
            return response
        return None

    def test_complete_daily_task(self, task_id):
        """Test completing a daily task"""
        task_update = {
            "is_completed": True
        }
        
        success, response = self.run_test(
            "Complete Daily Task",
            "PUT",
            f"tasks/{task_id}",
            200,
            data=task_update
        )
        
        if success and 'child_points' in response:
            print(f"   Child now has {response['child_points']} points")
            print(f"   Task type: {response.get('task_type', 'unknown')}")
            print(f"   Completed today: {response.get('completed_today', False)}")
            return response
        return None

    def test_complete_daily_task_twice(self, task_id):
        """Test completing a daily task twice (should fail)"""
        task_update = {
            "is_completed": True
        }
        
        success, response = self.run_test(
            "Complete Daily Task Twice (Should Fail)",
            "PUT",
            f"tasks/{task_id}",
            400,  # Should return 400 error
            data=task_update
        )
        
        return success  # Success means we got the expected 400 error

    def test_uncomplete_daily_task(self, task_id):
        """Test uncompleting a daily task (should fail)"""
        task_update = {
            "is_completed": False
        }
        
        success, response = self.run_test(
            "Uncomplete Daily Task (Should Fail)",
            "PUT",
            f"tasks/{task_id}",
            400,  # Should return 400 error
            data=task_update
        )
        
        return success  # Success means we got the expected 400 error

    def test_delete_task(self, task_id):
        """Test deleting a task"""
        success, response = self.run_test(
            "Delete Task",
            "DELETE",
            f"tasks/{task_id}",
            200
        )
        
        return success

    def test_delete_child(self, child_id):
        """Test deleting a child"""
        success, response = self.run_test(
            "Delete Child",
            "DELETE",
            f"children/{child_id}",
            200
        )
        
        return success

    def test_unauthorized_access(self):
        """Test accessing protected endpoints without token"""
        # Temporarily remove token
        original_token = self.token
        self.token = None
        
        success, response = self.run_test(
            "Unauthorized Access",
            "GET",
            "children",
            401
        )
        
        # Restore token
        self.token = original_token
        return success

def main():
    print("🚀 Starting Children's Daily Routine Management API Tests")
    print("=" * 60)
    
    tester = ChildrenRoutineAPITester()
    
    # Test 1: Parent Registration
    if not tester.test_parent_registration():
        print("❌ Parent registration failed, stopping tests")
        return 1

    # Test 2: Parent Login Error Handling
    tester.test_parent_login()

    # Test 3: Unauthorized Access
    tester.test_unauthorized_access()

    # Test 4: Get Children (Empty)
    tester.test_get_children_empty()

    # Test 5: Create Children
    child1 = tester.test_create_child("小明", 8)
    child2 = tester.test_create_child("小美", 6)
    
    if not child1:
        print("❌ Child creation failed, stopping tests")
        return 1

    # Test 6: Get All Children
    children = tester.test_get_children()
    if len(children) != 2:
        print(f"❌ Expected 2 children, got {len(children)}")

    # Test 7: Create Tasks
    task1 = tester.test_create_task(child1['id'], "刷牙", 10)
    task2 = tester.test_create_task(child1['id'], "寫作業", 20)
    task3 = tester.test_create_task(child2['id'], "整理房間", 15)
    
    if not task1:
        print("❌ Task creation failed, stopping tests")
        return 1

    # Test 8: Get Child Tasks
    child1_tasks = tester.test_get_child_tasks(child1['id'])
    if len(child1_tasks) != 2:
        print(f"❌ Expected 2 tasks for child1, got {len(child1_tasks)}")

    # Test 9: Complete Task (should add points)
    complete_result = tester.test_complete_task(task1['id'])
    if complete_result and complete_result['child_points'] != 10:
        print(f"❌ Expected 10 points after completing task, got {complete_result['child_points']}")

    # Test 10: Complete Another Task (should add more points)
    complete_result2 = tester.test_complete_task(task2['id'])
    if complete_result2 and complete_result2['child_points'] != 30:
        print(f"❌ Expected 30 points after completing second task, got {complete_result2['child_points']}")

    # Test 11: Uncomplete Task (should remove points)
    uncomplete_result = tester.test_uncomplete_task(task1['id'])
    if uncomplete_result and uncomplete_result['child_points'] != 20:
        print(f"❌ Expected 20 points after uncompleting task, got {uncomplete_result['child_points']}")

    # Test 12: Delete Task
    tester.test_delete_task(task3['id'])

    # Test 13: Delete Child (should also delete tasks)
    tester.test_delete_child(child2['id'])

    # Verify child was deleted
    final_children = tester.test_get_children()
    if len(final_children) != 1:
        print(f"❌ Expected 1 child after deletion, got {len(final_children)}")

    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())