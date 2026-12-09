// AutoLink CI/CD pipeline (CSC336 Assignment 3)
// Lint -> Build -> Containerized Deployment -> Containerized Selenium Testing -> Email
pipeline {
    agent any

    // Start a build whenever GitHub reports a push (needs the webhook from Part 7).
    triggers {
        githubPush()
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '15'))
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        NODE_IMAGE    = 'node:24-slim'
        APP_IMAGE     = 'autolink-app'
        TEST_IMAGE    = 'autolink-selenium'
        NETWORK       = 'autolink-net'
        DB_CONTAINER  = 'autolink-db'
        APP_CONTAINER = 'autolink-app'
        APP_PORT      = '4000'
        REPORT_DIR    = 'reports'
        // Secrets come from Jenkins credentials, never from the repository.
        DB_PASSWORD   = credentials('autolink-db-password')
        JWT_SECRET    = credentials('autolink-jwt-secret')
    }

    stages {
        stage('Code Linting') {
            agent {
                docker {
                    image "${NODE_IMAGE}"
                    reuseNode true
                }
            }
            environment {
                HOME = '/tmp'
            }
            steps {
                echo "Linting commit ${env.GIT_COMMIT}"
                sh 'rm -rf ${REPORT_DIR} && mkdir -p ${REPORT_DIR}'
                sh 'npm ci --no-audit --no-fund'
                // Formatting rules (Prettier)
                sh 'npm run format:check'
                // HTML report for the build page; never stops the build by itself.
                sh 'npx eslint . --format html --output-file ${REPORT_DIR}/eslint-report.html || true'
                // Readable results in the console; any error or warning fails the stage.
                sh 'npx eslint . --max-warnings=0'
            }
            post {
                always {
                    archiveArtifacts artifacts: 'reports/eslint-report.html', allowEmptyArchive: true
                }
            }
        }

        stage('Code Build') {
            agent {
                docker {
                    image "${NODE_IMAGE}"
                    reuseNode true
                }
            }
            environment {
                HOME = '/tmp'
            }
            steps {
                sh 'node --version && npm --version'
                sh 'npm ci --no-audit --no-fund'
                sh 'npm run build'
                sh 'test -f apps/client/dist/index.html'
                sh 'ls -lh apps/client/dist'
            }
            post {
                success {
                    archiveArtifacts artifacts: 'apps/client/dist/**', fingerprint: true
                }
            }
        }

        stage('Containerized Deployment') {
            steps {
                script {
                    docker.build("${APP_IMAGE}:${BUILD_NUMBER}", '.')
                }
                sh '''
                    docker tag ${APP_IMAGE}:${BUILD_NUMBER} ${APP_IMAGE}:latest
                    docker network create ${NETWORK} 2>/dev/null || true

                    # Database server: started once and kept, so data survives new deployments.
                    if [ -z "$(docker ps -q -f name=^${DB_CONTAINER}$)" ]; then
                        docker rm -f ${DB_CONTAINER} 2>/dev/null || true
                        docker run -d --name ${DB_CONTAINER} \
                            --network ${NETWORK} --restart unless-stopped \
                            -e POSTGRES_USER=autolink \
                            -e POSTGRES_PASSWORD="$DB_PASSWORD" \
                            -e POSTGRES_DB=autolink \
                            -v autolink-db-data:/var/lib/postgresql/data \
                            postgres:16-alpine
                    fi
                    for i in $(seq 1 30); do
                        docker exec ${DB_CONTAINER} pg_isready -h 127.0.0.1 -U autolink -d autolink && break
                        sleep 2
                    done

                    # Application: replaced on every build with the new image.
                    docker rm -f ${APP_CONTAINER} 2>/dev/null || true
                    docker run -d --name ${APP_CONTAINER} \
                        --network ${NETWORK} --restart unless-stopped \
                        -p ${APP_PORT}:4000 \
                        -e DATABASE_URL="postgres://autolink:${DB_PASSWORD}@${DB_CONTAINER}:5432/autolink" \
                        -e DATABASE_SSL=disable \
                        -e JWT_SECRET="$JWT_SECRET" \
                        -e ALLOW_HTTP=true \
                        -e TRUST_PROXY=0 \
                        -v autolink-uploads:/app/uploads \
                        ${APP_IMAGE}:${BUILD_NUMBER}

                    # The app must answer on its port and reach its database.
                    for i in $(seq 1 30); do
                        curl -sf http://localhost:${APP_PORT}/api/ready && break
                        sleep 2
                    done
                    echo
                    curl -sf http://localhost:${APP_PORT}/api/ready
                    echo
                    docker ps --filter name=autolink
                '''
            }
            post {
                failure {
                    sh 'docker logs --tail 50 ${APP_CONTAINER} || true'
                }
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                script {
                    docker.build("${TEST_IMAGE}:${BUILD_NUMBER}", 'selenium-tests')
                }
                sh '''
                    mkdir -p ${REPORT_DIR}
                    docker run --rm \
                        --network ${NETWORK} \
                        -u $(id -u):$(id -g) \
                        -e BASE_URL=http://${APP_CONTAINER}:4000 \
                        -v "$WORKSPACE/${REPORT_DIR}:/reports" \
                        ${TEST_IMAGE}:${BUILD_NUMBER}
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                    archiveArtifacts artifacts: 'reports/report.xml, reports/screenshots/*.png', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            // If an earlier stage failed, the tests never ran: attach a report that says so.
            sh '''
                mkdir -p ${REPORT_DIR}
                if [ ! -f ${REPORT_DIR}/report.xml ]; then
                    echo '<?xml version="1.0" encoding="UTF-8"?><testsuites><testsuite name="autolink-selenium" tests="0" failures="0" errors="0"><system-out>Selenium tests did not run because an earlier stage failed.</system-out></testsuite></testsuites>' > ${REPORT_DIR}/report.xml
                fi
            '''
            emailext(
                // Recipients come from Manage Jenkins -> System -> Extended E-mail Notification -> Default Recipients.
                to: '$DEFAULT_RECIPIENTS',
                subject: "AutoLink CI/CD - Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}",
                mimeType: 'text/html',
                body: """
                    <h2>AutoLink CI/CD pipeline finished</h2>
                    <p><b>Job:</b> ${env.JOB_NAME}</p>
                    <p><b>Build number:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                    <p><b>Duration:</b> ${currentBuild.durationString.replace(' and counting', '')}</p>
                    <p>The Selenium test report (report.xml, JUnit XML) is attached.</p>
                """,
                attachmentsPattern: 'reports/report.xml'
            )
            // Remove dangling image layers so the disk does not fill up.
            sh 'docker image prune -f || true'
        }
        success {
            echo "Build ${env.BUILD_NUMBER} deployed: http://<EC2-Public-IP>:${APP_PORT}"
        }
        failure {
            echo "Build ${env.BUILD_NUMBER} failed. Read the stage logs above."
        }
    }
}
