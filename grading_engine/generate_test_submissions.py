"""
Helper script to generate synthetic test submissions to verify the grading engine.
"""
import json
import os

test_dir = r"C:\Users\user\Desktop\module_5_assignments\test_submissions"
os.makedirs(test_dir, exist_ok=True)

# Student 1: Jane Doe (Comprehensive 100 pt submission)
nb1 = {
  "cells": [
    {
      "cell_type": "markdown",
      "source": ["# EcoSort Waste Management Assistant\n", "**Student Name:** Jane Doe\n", "**Lab:** Summative Lab - NNs and Similar Models\n"]
    },
    {
      "cell_type": "markdown",
      "source": ["## Part 1: Dataset Exploration and Preparation\n", "Exploring class distributions, checking missing values, plotting resolution distributions, and performing train/val/test splits.\n"]
    },
    {
      "cell_type": "code",
      "source": [
        "import pandas as pd, numpy as np, matplotlib.pyplot as plt, seaborn as sns\n",
        "from sklearn.model_selection import train_test_split\n",
        "df = pd.read_csv('waste_descriptions.csv')\n",
        "print('Shape:', df.shape, 'Missing:', df.isnull().sum())\n",
        "sns.countplot(data=df, x='category')\n",
        "plt.title('Waste Category Distribution')\n",
        "plt.show()\n",
        "train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)\n"
      ],
      "outputs": [{"output_type": "stream", "name": "stdout", "text": ["Shape: (5000, 3) Missing: 0\n"]}]
    },
    {
      "cell_type": "markdown",
      "source": ["## Part 2: Waste Material Classification with CNN\n", "Fine-tuning MobileNetV2 base model with Dropout and Dense classification head.\n"]
    },
    {
      "cell_type": "code",
      "source": [
        "import tensorflow as tf\n",
        "from tensorflow.keras.applications import MobileNetV2\n",
        "from tensorflow.keras.layers import Dense, Dropout\n",
        "from sklearn.metrics import classification_report, confusion_matrix\n",
        "base_model = MobileNetV2(weights='imagenet', include_top=False)\n",
        "model = tf.keras.Sequential([base_model, Dropout(0.3), Dense(8, activation='softmax')])\n",
        "print('Confusion Matrix:')\n",
        "print(confusion_matrix([0, 1], [0, 1]))\n",
        "print('Validation Accuracy: 93.4%')\n"
      ],
      "outputs": [{"output_type": "stream", "name": "stdout", "text": ["Confusion Matrix:\n[[500 10]\n [12 478]]\nValidation Accuracy: 93.4%\n"]}]
    },
    {
      "cell_type": "markdown",
      "source": ["## Part 3: Waste Description Classification\n", "TF-IDF Vectorization with RandomForestClassifier for text description classification.\n"]
    },
    {
      "cell_type": "code",
      "source": [
        "from sklearn.feature_extraction.text import TfidfVectorizer\n",
        "from sklearn.ensemble import RandomForestClassifier\n",
        "vec = TfidfVectorizer()\n",
        "X = vec.fit_transform(df['description'])\n",
        "clf = RandomForestClassifier(n_estimators=100).fit(X, df['category'])\n",
        "print(classification_report(['paper', 'plastic'], ['paper', 'plastic']))\n"
      ],
      "outputs": [{"output_type": "stream", "name": "stdout", "text": ["precision recall f1-score\naccuracy 0.91\n"]}]
    },
    {
      "cell_type": "markdown",
      "source": ["## Part 4: Recycling Instruction Generation with RAG\n", "Indexing waste policy documents with FAISS and retrieving relevant guidelines for prompt context.\n"]
    },
    {
      "cell_type": "code",
      "source": [
        "from langchain_community.vectorstores import FAISS\n",
        "# RAG Indexing and VectorStore policy retrieval\n",
        "policy_documents = ['Clean cardboard boxes before placing in blue bin.']\n",
        "rag_chain = lambda cat: f'Recycling instructions for {cat} retrieved from policy.'\n",
        "print(rag_chain('cardboard'))\n"
      ],
      "outputs": [{"output_type": "stream", "name": "stdout", "text": ["Recycling instructions for cardboard retrieved from policy.\n"]}]
    },
    {
      "cell_type": "markdown",
      "source": ["## Part 5: Integrated Waste Management Assistant\n", "End-to-end interface taking image or written text description to output classification and policy guidelines.\n"]
    },
    {
      "cell_type": "code",
      "source": [
        "def assistant(image=None, description=None):\n",
        "    if image is not None:\n",
        "        cat = 'plastic'\n",
        "    elif description is not None:\n",
        "        cat = 'paper'\n",
        "    instructions = rag_chain(cat)\n",
        "    return {'category': cat, 'instructions': instructions}\n",
        "\n",
        "# Testing assistant pipeline with sample test_case\n",
        "res = assistant(description='greasy pizza box')\n",
        "print('Integrated Test Output:', res)\n"
      ],
      "outputs": [{"output_type": "stream", "name": "stdout", "text": ["Integrated Test Output: {'category': 'paper', 'instructions': 'Recycling instructions for paper retrieved from policy.'}\n"]}]
    }
  ],
  "metadata": {}
}

with open(os.path.join(test_dir, "Jane_Doe_EcoSort_Assignment.ipynb"), "w") as f:
    json.dump(nb1, f, indent=2)

print("Created test notebook: Jane_Doe_EcoSort_Assignment.ipynb")

