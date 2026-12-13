// Sanity pipeline: @sanity scenarios (smoke + key happy paths + one negative per feature).
// Sits between smoke (every commit) and regression (nightly): runs every weekday at midday,
// or on demand with "Build with Parameters".
// Picked up automatically by the seed job -> job "eventhub-bdd-sanity".

// Branch to test. To run another branch once: open a build -> Replay -> change this value -> Run.
def BRANCH = 'develop'

pipeline {
    agent any

    triggers {
        // TZ pins the schedule to IST whatever the machine's clock is set to.
        cron('''TZ=Asia/Kolkata
H 13 * * 1-5''') // ~13:00 Mon–Fri IST; H spreads the exact minute to avoid load spikes
    }

    parameters {
        choice(name: 'BROWSER', choices: ['chrome', 'firefox', 'edge'], description: 'Browser to run on')
        string(name: 'WORKERS', defaultValue: '2', description: 'Parallel workers (pytest-xdist -n)')
        string(name: 'RERUNS', defaultValue: '1', description: 'Retries per failed scenario')
        string(name: 'BASE_URL', defaultValue: 'https://eventhub.rahulshettyacademy.com', description: 'App under test')
    }

    options {
        skipDefaultCheckout() // the Checkout stage below does it, using BRANCH
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    environment {
        PATH = "/Library/Frameworks/Python.framework/Versions/3.13/bin:/usr/local/bin:/opt/homebrew/bin:${env.PATH}"
        CI = 'true'
        HEADLESS = 'true'
        MARKERS = 'sanity'
        // `params` is empty on a job's very first build (the seed job triggers one), so fall back to defaults.
        BROWSER = "${params.BROWSER ?: 'chrome'}"
        WORKERS = "${params.WORKERS ?: '2'}"
        RERUNS = "${params.RERUNS ?: '1'}"
        BASE_URL = "${params.BASE_URL ?: 'https://eventhub.rahulshettyacademy.com'}"
    }

    stages {
        stage('Checkout') {
            steps {
                // Same repo and credentials as the job; only the branch comes from BRANCH above.
                checkout([$class: 'GitSCM',
                          branches: [[name: "*/${BRANCH}"]],
                          userRemoteConfigs: scm.userRemoteConfigs])
                echo "Testing branch: ${BRANCH}"
            }
        }

        stage('Install') {
            steps {
                sh '''
                    python3 --version
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -q --upgrade pip
                    pip install -q -r requirements.txt
                    rm -rf reports logs
                '''
            }
        }

        stage('Sanity Tests') {
            steps {
                // Jenkins credential (Username with password), ID 'eventhub-test-user'.
                withCredentials([usernamePassword(credentialsId: 'eventhub-test-user',
                                                  usernameVariable: 'EVENTHUB_USERNAME',
                                                  passwordVariable: 'EVENTHUB_PASSWORD')]) {
                    sh '''
                        . .venv/bin/activate
                        pytest --headless --browser "$BROWSER" -m "$MARKERS" \
                               -n "$WORKERS" --reruns "$RERUNS" --reruns-delay 2 \
                               --junitxml=reports/junit.xml
                    '''
                }
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
            // Allure Jenkins plugin: adds an "Allure Report" link to the build page.
            allure results: [[path: 'reports/allure-results']]
            archiveArtifacts artifacts: 'reports/report.html, reports/junit.xml', allowEmptyArchive: true
            archiveArtifacts artifacts: 'reports/screenshots/**, logs/**', allowEmptyArchive: true
        }
        failure {
            echo "Sanity tests failed on ${env.BROWSER}. Check Test Results, the Allure Report, report.html and screenshots."
        }
    }
}
