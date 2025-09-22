import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import cross_val_score, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import make_scorer, r2_score
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.linear_model import Lasso, Ridge



# Функция для оценки модели через кросс-валидацию
def evaluate_model(model, x, y):
    scores = cross_val_score(model, x.reshape(-1, 1), y, cv=5, scoring='r2')
    return scores.mean()


def find_optimal_model(x, y):
    # Определяем модели для перебора
    models = {
        'Линейная': Pipeline([
            ('poly', PolynomialFeatures(degree=1)),
            ('linear', LinearRegression())
        ]),
        'Полином 2 степени': Pipeline([
            ('poly', PolynomialFeatures(degree=2)),
            ('linear', LinearRegression())
        ]),
        'Полином 3 степени': Pipeline([
            ('poly', PolynomialFeatures(degree=3)),
            ('linear', LinearRegression())
        ]),
        'Полином 4 степени': Pipeline([
            ('poly', PolynomialFeatures(degree=4)),
            ('linear', LinearRegression())
        ]),
        'Полином 5 степени': Pipeline([
            ('poly', PolynomialFeatures(degree=5)),
            ('linear', LinearRegression())
        ]),
        # 'Decision Tree': DecisionTreeRegressor(max_depth=5),
        # 'Random Forest': RandomForestRegressor(n_estimators=100, max_depth=10),
        # 'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, learning_rate=0.1),
        'Опорные вектора': SVR(kernel='rbf', C=1.0, epsilon=0.2),
        'Лассо': Lasso(alpha=0.1),
        'Ридж': Ridge(alpha=1.0),
    }

    best_score = -np.inf
    best_model_name = None
    best_model = None

    for name, model in models.items():
        score = evaluate_model(model, x, y)
        # print(f"{name}: R2={score:.3f}")
        if score > best_score:
            best_score = score
            best_model_name = name
            best_model = model

    print(f"\nЛучшая модель: {best_model_name} со средним R2={best_score:.3f}")

    # Обучаем выбранную модель на полном наборе
    best_model.fit(x.reshape(-1, 1), y)

    # Предсказания для визуализации
    x_plot = np.linspace(x.min(), x.max(), 200)
    y_plot = best_model.predict(x_plot.reshape(-1, 1))

    # Визуализация
    plt.scatter(x, y, color='blue', alpha=0.5, label='Данные')
    plt.plot(x_plot, y_plot, color='red', label='Лучшая модель')
    plt.legend()
    plt.xlabel('x')
    plt.ylabel('y')
    plt.title('Автоматический подбор модели регрессии')
    plt.savefig('regression_plot.png')

    return best_model_name, best_model, x_plot, y_plot


if __name__ == '__main__':
    np.random.seed(0)
    x = np.linspace(0, 10, 100)
    y = 3 * x ** 2 + 2 * x + 5 + np.random.randn(100) * 10
    find_optimal_model(x, y)