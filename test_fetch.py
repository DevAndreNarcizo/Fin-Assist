import os
from dotenv import load_dotenv
load_dotenv()

from src.controllers.auth_controller import AuthController
from src.controllers.transaction_controller import TransactionController
from src.controllers.goal_controller import GoalController
from src.controllers.ml_controller import MLController

def test_fetch():
    auth = AuthController()
    # Assume we use the current user or the one in DB
    user = auth.get_current_user()
    if not user:
        print("No user logged in session. Trying to mock user.")
        class MockUser:
            id = '31fbf13b-edfd-4da2-9051-c3f8ccd3c725'
            email = 'andrenarcizo04@gmail.com'
        user = MockUser()
        
    print(f"Testing for user {user.id}")
    
    tc = TransactionController(user)
    gc = GoalController(user)
    ml = MLController(user.id)
    
    try:
        saldo = tc.get_balance()
        print("Saldo:", saldo)
    except Exception as e:
        print("Error in get_balance:", e)

    try:
        transacoes = tc.get_transactions()
        print("Transacoes count:", len(transacoes))
    except Exception as e:
        print("Error in get_transactions:", e)

    try:
        metas = gc.get_goals()
        print("Metas count:", len(metas))
    except Exception as e:
        print("Error in get_goals:", e)

    try:
        prediction = ml.predict_next_month_spending()
        print("Prediction:", prediction)
        if prediction is None:
            prediction = {}
        prev_gastos = prediction.get('predicted_total', 0)
        prev_conf = prediction.get('confidence', 0)
        print("Prev gastos:", prev_gastos)
    except Exception as e:
        print("Error in predict_next_month_spending:", e)
        
if __name__ == '__main__':
    test_fetch()
