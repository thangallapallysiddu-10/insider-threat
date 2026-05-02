# Libraries
import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.io as pio
from scipy import stats
from scipy.stats import spearmanr, kendalltau, chi2_contingency, f_oneway
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from django.shortcuts import render, redirect
import warnings
import io
import base64
import json
import os

sns.set_theme(style="whitegrid")
warnings.filterwarnings("ignore")

CACHE_DIR = "media/cache"
os.makedirs(CACHE_DIR, exist_ok=True)
GRAPH_CACHE = os.path.join(CACHE_DIR, "graph_cache.json")


def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=90, facecolor='white')
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()
    plt.close(fig)
    return img_str


def plotly_to_html(fig):
    return pio.to_html(fig, full_html=False, include_plotlyjs='cdn')


def _build_charts(dataset_path=r"media/augmented_dataset1.csv"):
    """Generate all charts and model results. Called only once, then cached."""
    if not os.path.exists(dataset_path):
        return {}, []

    df = pd.read_csv(dataset_path, low_memory=False)

    for col in df.select_dtypes(include=['object']).columns:
        if col != 'Date':
            df[col] = df[col].astype('category')
    df = df.sort_values(by='Year', ascending=True).reset_index(drop=True)

    charts = {}
    num_cols = ['Year', 'Financial Loss (in Million $)', 'Number of Affected Users', 'Incident Resolution Time (in Hours)']
    cat_cols = ['Country', 'Attack Type', 'Target Industry', 'Attack Source', 'Security Vulnerability Type', 'Defense Mechanism Used']

    # Chart 1
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.boxplot(data=df[num_cols], ax=ax, palette='Set2')
    ax.set_title('Box Plot of Cybersecurity Threats Outliers', fontsize=14, fontweight='bold')
    charts['boxplot'] = fig_to_base64(fig)

    # Chart 2
    fig, axes = plt.subplots((len(cat_cols) + 1) // 2, 2, figsize=(14, len(cat_cols) * 2.5))
    for i, (col, ax) in enumerate(zip(cat_cols, axes.flatten())):
        sns.countplot(y=col, data=df, ax=ax, palette='Set2')
        ax.set_title(f'Distribution of {col}', fontsize=11, fontweight='bold')
    for j in range(i + 1, len(axes.flatten())):
        axes.flatten()[j].set_visible(False)
    fig.tight_layout()
    charts['cat_dist'] = fig_to_base64(fig)

    # Chart 3
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for i, (col, ax) in enumerate(zip(num_cols, axes.flatten())):
        sns.histplot(df[col], bins=10, kde=True, ax=ax, color='#4A90E2')
        ax.set_title(f'Distribution of {col}', fontsize=11, fontweight='bold')
    fig.tight_layout()
    charts['num_dist'] = fig_to_base64(fig)

    # Chart 4 - pairplot
    g = sns.pairplot(df[num_cols], diag_kind='kde', plot_kws={'alpha': 0.5, 'color': '#4A90E2'})
    g.figure.suptitle('Relationships Between Numerical Variables', y=1.02, fontsize=14, fontweight='bold')
    charts['pairplot'] = fig_to_base64(g.figure)

    # Chart 5
    incidents_df = df.groupby('Year', observed=False).size().reset_index(name='Incident Count')
    pfig = px.line(incidents_df, x='Year', y='Incident Count', title='Incidents Over Time', markers=True)
    pfig.update_layout(template='plotly_white')
    charts['incidents_time'] = plotly_to_html(pfig)

    # Chart 6
    loss_df = df.groupby('Country', observed=False)['Financial Loss (in Million $)'].sum().reset_index()
    pfig = px.scatter(loss_df, x='Country', y='Financial Loss (in Million $)', size='Financial Loss (in Million $)', color='Country', title='Financial Loss by Country')
    pfig.update_layout(template='plotly_white')
    charts['loss_country'] = plotly_to_html(pfig)

    # Chart 7
    pivot = df.pivot_table(index='Target Industry', columns='Security Vulnerability Type', aggfunc='size', fill_value=0)
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.heatmap(pivot, annot=True, fmt="d", cmap="YlGnBu", ax=ax)
    ax.set_title('Vulnerabilities by Industry', fontsize=14, fontweight='bold')
    fig.tight_layout()
    charts['vuln_heatmap'] = fig_to_base64(fig)

    # Chart 8
    loss_attack = df.groupby('Attack Type', observed=False)['Financial Loss (in Million $)'].mean().reset_index()
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = sns.barplot(data=loss_attack, x='Attack Type', y='Financial Loss (in Million $)', palette='coolwarm', ax=ax)
    for bar in bars.patches:
        if bar.get_height():
            ax.annotate(f'{int(bar.get_height())}', (bar.get_x() + bar.get_width() / 2, bar.get_height()), ha='center', va='bottom', fontsize=9)
    ax.set_title('Average Financial Loss by Attack Type', fontsize=14, fontweight='bold')
    plt.xticks(rotation=45, ha='right')
    fig.tight_layout()
    charts['loss_attack'] = fig_to_base64(fig)

    # Chart 9
    pfig = px.scatter(df, x='Number of Affected Users', y='Financial Loss (in Million $)', color='Attack Type', size='Financial Loss (in Million $)', title='Users vs Financial Loss')
    pfig.update_layout(template='plotly_white')
    charts['users_loss'] = plotly_to_html(pfig)

    # Chart 10
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.boxplot(data=df, x='Attack Type', y='Incident Resolution Time (in Hours)', palette='Set2', ax=ax)
    ax.set_title('Resolution Time by Attack Type', fontsize=14, fontweight='bold')
    plt.xticks(rotation=45, ha='right')
    fig.tight_layout()
    charts['resolution_time'] = fig_to_base64(fig)

    # Chart 11
    trend_df = df.groupby(['Year', 'Attack Type'], observed=False).size().reset_index(name='Count')
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.lineplot(data=trend_df, x='Year', y='Count', hue='Attack Type', marker='o', palette='Set2', ax=ax)
    ax.set_title('Attack Types Over Years', fontsize=14, fontweight='bold')
    fig.tight_layout()
    charts['attack_trend'] = fig_to_base64(fig)

    # Chart 12 - Model Evaluation
    categorical_cols = ['Target Industry', 'Attack Source', 'Security Vulnerability Type', 'Defense Mechanism Used']
    numeric_model_cols = ['Financial Loss (in Million $)', 'Number of Affected Users']

    X = df[categorical_cols + numeric_model_cols].copy()
    y = df['Attack Type'].astype(str)

    cat_imputer = SimpleImputer(strategy='most_frequent')
    num_imputer = SimpleImputer(strategy='mean')
    X[categorical_cols] = cat_imputer.fit_transform(X[categorical_cols])
    X[numeric_model_cols] = num_imputer.fit_transform(X[numeric_model_cols])

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)

    preprocessor = ColumnTransformer([
        ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_cols),
        ('num', 'passthrough', numeric_model_cols)
    ])
    X_processed = preprocessor.fit_transform(X).toarray()

    smote = SMOTE(random_state=42)
    X_resampled, y_resampled = smote.fit_resample(X_processed, y_encoded)
    X_train, X_test, y_train, y_test = train_test_split(X_resampled, y_resampled, test_size=0.2, random_state=42)

    classifiers = {
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "Decision Tree": DecisionTreeClassifier(),
        "Random Forest": RandomForestClassifier(),
        "AdaBoost": AdaBoostClassifier(),
        "SVM": SVC(),
        "KNN": KNeighborsClassifier(),
        "Naive Bayes": GaussianNB(),
        "XGBoost": XGBClassifier(use_label_encoder=False, eval_metric='mlogloss')
    }

    model_results = []
    for name, model in classifiers.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        model_results.append({
            'name': name,
            'accuracy': round(accuracy_score(y_test, y_pred) * 100, 2),
            'precision': round(precision_score(y_test, y_pred, average='macro') * 100, 2),
            'recall': round(recall_score(y_test, y_pred, average='macro') * 100, 2),
            'f1': round(f1_score(y_test, y_pred, average='macro') * 100, 2),
        })

    names = [r['name'] for r in model_results]
    accs = [r['accuracy'] for r in model_results]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars_plot = ax.barh(names, accs, color='#4A90E2')
    ax.set_xlabel('Accuracy (%)')
    ax.set_title('Model Accuracy Comparison', fontsize=14, fontweight='bold')
    ax.set_xlim(0, 105)
    for bar in bars_plot:
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2, f'{bar.get_width():.1f}%', va='center', fontsize=9)
    fig.tight_layout()
    charts['model_accuracy'] = fig_to_base64(fig)

    return charts, model_results


def graphs(request):
    if not request.session.get('user_id'):
        return redirect('userlogin')

    # Serve from cache if available
    if os.path.exists(GRAPH_CACHE):
        with open(GRAPH_CACHE, 'r') as f:
            cached = json.load(f)
        return render(request, "users/graph.html", {
            'charts': cached['charts'],
            'model_results': cached['model_results'],
        })

    # First time — generate and cache
    charts, model_results = _build_charts()

    if not charts:
        return render(request, "users/graph.html", {'error': 'Default dataset missing. Graphs could not be generated.'})

    with open(GRAPH_CACHE, 'w') as f:
        json.dump({'charts': charts, 'model_results': model_results}, f)

    return render(request, "users/graph.html", {
        'charts': charts,
        'model_results': model_results,
    })