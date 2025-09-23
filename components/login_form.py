# Компонент формы авторизации
from dash import dcc, html
import dash_bootstrap_components as dbc


def create_login_form():
    return dbc.Container([
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Авторизация в DOTS", className="text-center h4"),
                    dbc.CardBody([
                        html.Div(id='login-alert'),
                        dbc.Form([
                            dbc.InputGroup([
                                dbc.InputGroupText("👤"),
                                dbc.Input(
                                    id='login-username',
                                    type='text',
                                    placeholder='Логин',
                                    className='mb-3'
                                ),
                            ], className='mb-3'),
                            dbc.InputGroup([
                                dbc.InputGroupText("🔒"),
                                dbc.Input(
                                    id='login-password',
                                    type='password',
                                    placeholder='Пароль',
                                    className='mb-3'
                                ),
                            ], className='mb-3'),
                            dbc.Button(
                                "Войти",
                                id='login-button',
                                color='primary',
                                className='w-100',
                                size='lg'
                            )
                        ])
                    ])
                ], style={'maxWidth': '400px', 'margin': '100px auto'})
            ])
        ])
    ], fluid=True)